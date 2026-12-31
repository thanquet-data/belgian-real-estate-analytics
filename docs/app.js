const DATA_URL = "assets/data/dashboard.json";
const money = value => value == null ? "No published value" : new Intl.NumberFormat("en-US", {style:"currency", currency:"EUR", maximumFractionDigits:0}).format(Number(value));
const number = value => value == null ? "—" : new Intl.NumberFormat("en-US").format(Number(value));
const byYear = (rows, property, location) => rows.filter(r => r.property_type === property && (!location || r.location === location)).sort((a,b) => a.year-b.year);

async function loadDashboard() {
  const data = await fetch(DATA_URL).then(r => r.json());
  const s = data.summary;
  document.querySelector("#row-count").textContent = number(s.municipality_rows);
  document.querySelector("#municipality-count").textContent = number(s.municipalities_in_latest_reference);
  document.querySelector("#period").textContent = "2017-2024";
  document.querySelector("#conclusions").innerHTML = s.conclusions.map(c => `<li class="conclusion-card">${c}</li>`).join("");
  const propertyOptions = [...new Map(data.map.map(r => [r.property_type, r.property_label])).entries()];
  const property = document.querySelector("#property");
  property.innerHTML = propertyOptions.map(([value,label]) => `<option value="${value}">${label}</option>`).join("");
  drawTrend(data, property.value);
  drawRanking(data, property.value);
  drawMap(data, property.value, 2025);
  property.addEventListener("change", () => { drawTrend(data, property.value); drawRanking(data, property.value); drawMap(data, property.value, Number(document.querySelector("#map-year").value)); });
  document.querySelector("#map-year").addEventListener("change", e => drawMap(data, property.value, Number(e.target.value)));
}

function drawTrend(data, property) {
  const locations = {"REGION FLAMANDE":"Flanders","REGION WALLONNE":"Wallonia","REGION DE BRUXELLES-CAPITALE":"Brussels-Capital"};
  const traces = Object.entries(locations).map(([location, label]) => { const rows = byYear(data.trends, property, location); return {x:rows.map(r=>r.year), y:rows.map(r=>r.median_price), name:label, mode:"lines+markers", hovertemplate:"%{x}: %{y:,.0f} EUR<extra></extra>"}; });
  Plotly.newPlot("trend", traces, {paper_bgcolor:"transparent",plot_bgcolor:"transparent",font:{color:"#F1F5F9"},margin:{t:70,r:20,b:45,l:60},xaxis:{gridcolor:"#2a3a55",dtick:1},yaxis:{gridcolor:"#2a3a55",tickprefix:"EUR ",separatethousands:true},legend:{orientation:"h",y:1.18,x:.5,xanchor:"center",yanchor:"bottom",entrywidth:130,entrywidthmode:"pixels"}}, {responsive:true,displayModeBar:false});
}

function drawRanking(data, property) {
  const rows = data.ranking.filter(r=>r.property_type===property).sort((a,b)=>a.price_rank-b.price_rank).slice(0,12);
  const root = document.querySelector("#ranking");
  const layoutForWidth = width => {
    const tickCount = width < 420 ? 3 : width < 620 ? 4 : 6;
    return {paper_bgcolor:"transparent",plot_bgcolor:"transparent",font:{color:"#F1F5F9"},margin:{t:20,r:12,b:42,l:Math.min(155, Math.max(132, width * .36))},xaxis:{gridcolor:"#2a3a55",tickmode:"auto",nticks:tickCount,tickformat:"~s",tickprefix:"€",tickfont:{size:11},automargin:true},yaxis:{gridcolor:"transparent",automargin:true}};
  };
  const trace = {x:rows.map(r=>r.median_price).reverse(),y:rows.map(r=>r.location).reverse(),type:"bar",orientation:"h",marker:{color:"#2DD4BF"},customdata:rows.map(r=>[r.transactions]),hovertemplate:"%{y}<br>Median price: %{x:,.0f} EUR<br>Transactions: %{customdata[0]:,}<extra></extra>"};
  root._rankingObserver?.disconnect();
  Plotly.newPlot(root, [trace], layoutForWidth(root.clientWidth), {responsive:true,displayModeBar:false}).then(() => {
    let lastWidth = root.clientWidth;
    root._rankingObserver = new ResizeObserver(() => {
      const width = root.clientWidth;
      if (Math.abs(width - lastWidth) < 40) return;
      lastWidth = width;
      Plotly.relayout(root, layoutForWidth(width));
    });
    root._rankingObserver.observe(root);
  });
}

function drawMap(data, property, year) {
  fetch("assets/data/municipalities.geojson").then(r=>r.json()).then(geo => {
    const rows = data.map.filter(r=>r.property_type===property && r.year===year);
    const byCode = new Map(rows.map(r=>[String(r.nis_code), r]));
    const root = document.querySelector("#map");
    root.replaceChildren();
    root.classList.add("svg-map");
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Belgian municipality median price map");
    svg.classList.add("map-svg");
    const tooltip = document.createElement("div");
    tooltip.className = "map-tooltip";
    tooltip.hidden = true;
    root.append(tooltip, svg);

    const points = [];
    const collect = value => {
      if (Array.isArray(value) && typeof value[0] === "number") points.push(value);
      else if (Array.isArray(value)) value.forEach(collect);
    };
    geo.features.forEach(feature => collect(feature.geometry.coordinates));
    const minLon = Math.min(...points.map(p=>p[0]));
    const maxLon = Math.max(...points.map(p=>p[0]));
    const minLat = Math.min(...points.map(p=>p[1]));
    const maxLat = Math.max(...points.map(p=>p[1]));
    const midLat = (minLat + maxLat) / 2;
    const lonFactor = Math.cos(midLat * Math.PI / 180);
    const priceStops = [[0,"#465266"],[100000,"#123C5A"],[250000,"#0E7490"],[500000,"#2DD4BF"],[1000000,"#A7F3D0"]];
    const colorFor = value => {
      if (value == null) return "#465266";
      for (let i=1;i<priceStops.length;i++) if (value <= priceStops[i][0]) return priceStops[i][1];
      return priceStops[priceStops.length-1][1];
    };
    const pathFor = (coordinates, project) => coordinates.map(ring => `${ring.map((point,i)=>`${i ? "L" : "M"}${project(point[0],point[1])[0].toFixed(2)},${project(point[0],point[1])[1].toFixed(2)}`).join("")}Z`).join("");
    const geometryPath = (geometry, project) => geometry.type === "Polygon" ? pathFor(geometry.coordinates, project) : geometry.coordinates.map(polygon => pathFor(polygon, project)).join("");
    const render = () => {
      const width = Math.max(280, root.clientWidth);
      const height = Math.max(300, root.clientHeight);
      const legendHeight = 82;
      const mapHeight = height - legendHeight;
      const pad = 18;
      const scale = Math.min((width - pad * 2) / ((maxLon - minLon) * lonFactor), (mapHeight - pad * 2) / (maxLat - minLat));
      const drawnWidth = (maxLon - minLon) * lonFactor * scale;
      const drawnHeight = (maxLat - minLat) * scale;
      const xOffset = (width - drawnWidth) / 2;
      const yOffset = (mapHeight - drawnHeight) / 2;
      const project = (lon, lat) => [xOffset + (lon - minLon) * lonFactor * scale, yOffset + (maxLat - lat) * scale];
      svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      svg.setAttribute("width", width);
      svg.setAttribute("height", height);
      svg.replaceChildren();
      const mapGroup = document.createElementNS(ns, "g");
      mapGroup.setAttribute("class", "municipality-layer");
      geo.features.forEach(feature => {
        const code = String(feature.properties.nis_code);
        const row = byCode.get(code);
        const value = row?.median_price == null ? null : Number(row.median_price);
        const path = document.createElementNS(ns, "path");
        path.setAttribute("d", geometryPath(feature.geometry, project));
        path.setAttribute("fill", colorFor(value));
        path.setAttribute("stroke", "#0B1426");
        path.setAttribute("stroke-width", ".45");
        path.setAttribute("vector-effect", "non-scaling-stroke");
        const location = row?.location || feature.properties.name || "Municipality";
        const status = value == null ? "No data" : "Published";
        const transactionText = row?.transactions == null ? "No published transaction count" : `${number(row.transactions)} transactions`;
        const text = `${location}\nStatus: ${status}\nMedian: ${money(value)}\n${transactionText}`;
        const title = document.createElementNS(ns, "title");
        title.textContent = text;
        path.appendChild(title);
        path.addEventListener("pointerenter", event => {
          tooltip.textContent = text;
          tooltip.hidden = false;
          tooltip.style.left = `${Math.min(event.offsetX + 12, width - 210)}px`;
          tooltip.style.top = `${Math.max(event.offsetY - 58, 8)}px`;
        });
        path.addEventListener("pointermove", event => {
          tooltip.style.left = `${Math.min(event.offsetX + 12, width - 210)}px`;
          tooltip.style.top = `${Math.max(event.offsetY - 58, 8)}px`;
        });
        path.addEventListener("pointerleave", () => { tooltip.hidden = true; });
        mapGroup.appendChild(path);
      });
      svg.appendChild(mapGroup);
      const legend = document.createElementNS(ns, "g");
      legend.setAttribute("class", "map-legend");
      const legendY = mapHeight + 22;
      const legendStart = Math.max(14, (width - Math.min(760, width - 28)) / 2);
      const legendWidth = Math.min(760, width - 28);
      priceStops.forEach(([value,color], i) => {
        const x = legendStart + (value / 1000000) * legendWidth;
        const rect = document.createElementNS(ns, "rect");
        rect.setAttribute("x", x); rect.setAttribute("y", legendY); rect.setAttribute("width", i === priceStops.length - 1 ? 2 : legendWidth / 10); rect.setAttribute("height", 12); rect.setAttribute("fill", color);
        legend.appendChild(rect);
        const label = document.createElementNS(ns, "text");
        label.setAttribute("x", x); label.setAttribute("y", legendY + 31); label.textContent = value === 0 ? "No data" : `EUR ${value >= 1000000 ? "1m" : `${value / 1000}k`}`;
        legend.appendChild(label);
      });
      const title = document.createElementNS(ns, "text");
      title.setAttribute("x", legendStart); title.setAttribute("y", legendY - 7); title.textContent = "Median price (EUR)";
      legend.appendChild(title);
      svg.appendChild(legend);
    };
    render();
    new ResizeObserver(render).observe(root);
  });
}

loadDashboard().catch(error => { document.querySelector("#error").textContent = `Dashboard data could not be loaded: ${error.message}`; });
