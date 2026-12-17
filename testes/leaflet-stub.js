window.__PL=[];
(function(){const ch=o=>new Proxy(function(){},{get:(t,k)=>k==='__o'?o:(k in o?o[k]:(...a)=>ch({})),apply:()=>ch({})});
function layer(extra){const o={addTo(){return this},bindTooltip(){return this},on(){return this},clearLayers(){window.__PL=window.__PL.filter(x=>x.g!==this)},...extra};return o}
window.L={map(){return layer({setView(){return this},fitBounds(){},removeLayer(){},on(){},invalidateSize(){},getZoom(){return 13},setZoom(){},panTo(){},getBounds(){return{contains(){return true}}}})},
tileLayer(){return layer({})},layerGroup(){return layer({})},
polyline(p,o){let l=layer({});l.addTo=function(g){window.__PL.push({p,o,g});return this};return l},
marker(c,o){let l=layer({});l.addTo=function(g){(window.__MK=window.__MK||[]).push({c,o,g});return this};return l},
divIcon(o){return o},circle(){return layer({})},polygon(){return layer({})},circleMarker(){return layer({})},latLngBounds(){return{pad(){return this},extend(){return this}}},control:{scale(){return layer({})}},DomUtil:{},Util:{}};})();
