module.exports = {
  uiPort: process.env.PORT || 1880,
  mqttReconnectTime: 1500,
  debugMaxLength: 1000,
  flowFile: "flows.json",
  flowFilePretty: true,
  userDir: __dirname,
};

