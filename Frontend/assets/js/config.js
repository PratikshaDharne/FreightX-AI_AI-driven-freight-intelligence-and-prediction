/* FreightX AI | Frontend configuration. The frontend talks only to the FastAPI backend (no demo data). */
(function(){
  var local = location.protocol === 'file:' || location.port !== '8010';
  window.FREIGHTX_CONFIG = {
    APP_NAME: "FreightX AI",
    // When the page is opened from the backend itself (http://127.0.0.1:8010) requests stay on the same origin.
    // Otherwise (file:// or another dev server) they go to the address below. Change it if your backend runs elsewhere.
    API_BASE_URL: local ? "http://127.0.0.1:8010" : "",
    REQUEST_TIMEOUT_MS: 60000
  };
})();
