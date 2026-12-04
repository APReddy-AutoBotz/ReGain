// On GPU-less Linux runners, use the same software OpenGL driver for
// compositing and WebGL. The tests still collect the full browser console.
module.exports = {
  channel:process.env.REGAIN_BROWSER || "msedge",
  headless:true,
  args:process.platform==="linux" ? ["--enable-gpu","--use-gl=angle","--use-angle=swiftshader"] : []
};
