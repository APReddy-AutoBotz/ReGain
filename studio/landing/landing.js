// Preserve the complete query when resolving a shared link from the old front page.
const legacy = new URLSearchParams(location.search).get("experiment");
if (legacy === "ankle-brake" || legacy === "sensor-loss") {
  location.replace("./exploratory.html" + location.search + location.hash);
} else {
  document.addEventListener("DOMContentLoaded", () => {
    const recording = document.getElementById("recording");
    function fitRecording() {
      const body = recording.contentDocument?.body;
      if (!body) return;
      const fit = () => { recording.style.height = Math.ceil(body.getBoundingClientRect().height) + "px"; };
      new ResizeObserver(fit).observe(body);
      fit();
    }
    recording.addEventListener("load", fitRecording, {once:true});
    if (recording.contentDocument?.URL.includes("compare.html") && recording.contentDocument.readyState === "complete") fitRecording();
  });
}
