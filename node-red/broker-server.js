const { createServer } = require("node:net");
const { Aedes } = require("aedes");

async function main() {
  const host = process.env.MQTT_HOST || "127.0.0.1";
  const port = Number(process.env.MQTT_PORT || 1883);

  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("MQTT_PORT must be an integer between 1 and 65535");
  }

  const broker = await Aedes.createBroker();
  const server = createServer(broker.handle);

  server.on("error", (error) => {
    console.error(`MQTT broker failed: ${error.message}`);
    process.exitCode = 1;
  });

  server.listen(port, host, () => {
    console.log(`Local MQTT broker listening on mqtt://${host}:${port}`);
  });
}

main().catch((error) => {
  console.error(`MQTT broker failed to start: ${error.message}`);
  process.exitCode = 1;
});
