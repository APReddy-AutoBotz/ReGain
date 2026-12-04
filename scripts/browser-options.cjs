// The hosted Linux job supplies an X display and Mesa software OpenGL so
// compositing and WebGL use the same desktop driver.
module.exports = {
  channel:process.env.REGAIN_BROWSER || "msedge",
  headless:true,
  args:process.platform==="linux" && process.env.DISPLAY ?
    ["--enable-gpu","--ignore-gpu-blocklist","--use-gl=angle","--use-angle=gl"] : []
};
