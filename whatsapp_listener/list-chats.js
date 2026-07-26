/* Prints every chat's WhatsApp ID and name so you can find the right
 * TARGET_CHAT_ID for .env. Run once with `npm run list-chats`. */

require("dotenv").config();
const { Client, LocalAuth } = require("whatsapp-web.js");
const qrcode = require("qrcode-terminal");

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: { headless: true },
});

client.on("qr", (qr) => {
  console.log("Scan this QR code with WhatsApp (Linked Devices):");
  qrcode.generate(qr, { small: true });
});

client.on("ready", async () => {
  const chats = await client.getChats();
  console.log("id\tname");
  for (const chat of chats) {
    console.log(`${chat.id._serialized}\t${chat.name}`);
  }
  process.exit(0);
});

client.initialize();
