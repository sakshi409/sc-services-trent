// webpack.config.js
const JavaScriptObfuscator = require('webpack-obfuscator');
module.exports = (config, options) => {
  if (config.mode === 'production') {
    config.plugins.push(new JavaScriptObfuscator({
      rotateStringArray: true, // customizable options https://github.com/javascript-obfuscator/javascript-obfuscator#javascript-obfuscator-options
    }, ['exclude_bundle.js']));
  }
}