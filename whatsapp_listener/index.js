/* Links to your WhatsApp account (via WhatsApp Web, unofficially -- see the
 * README for the ToS/ban-risk caveat) and forwards every message from
 * TARGET_CHAT_ID to the Python webhook server (../webhook_server.py), which
 * parses it as a trade signal and, if valid, executes it on Binance. */

require("dotenv").config();
const { Client, LocalAuth } = require("whatsapp-web.js");
const qrcode = require("qrcode-terminal");

const TARGET_CHAT_ID = process.env.TARGET_CHAT_ID;
const WEBHOOK_URL = process.env.WEBHOOK_URL || "http://127.0.0.1:8000/signal";
const WEBHOOK_SECRET = process.env.WEBHOOK_SECRET;

if (!TARGET_CHAT_ID) {
  console.error(
    "TARGET_CHAT_ID is required (see .env.example) -- run `npm run list-chats` first to find it."
  );
  process.exit(1);
}
if (!WEBHOOK_SECRET) {
  console.error(
    "WEBHOOK_SECRET is required and must match the value in the Python bot's .env."
  );
  process.exit(1);
}

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: { headless: true },
});

client.on("qr", (qr) => {
  console.log("Scan this QR code with WhatsApp (Linked Devices):");
  qrcode.generate(qr, { small: true });
});

client.on("ready", () => {
  console.log(
    `WhatsApp listener ready. Forwarding messages from ${TARGET_CHAT_ID} to ${WEBHOOK_URL}`
  );
});

client.on("message", async (msg) => {
  if (msg.from !== TARGET_CHAT_ID) return;

  console.log(`Signal channel message: ${msg.body}`);
  try {
    const response = await fetch(WEBHOOK_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Webhook-Secret": WEBHOOK_SECRET,
      },
      body: JSON.stringify({ text: msg.body }),
    });
    const result = await response.json();
    if (!response.ok) {
      console.warn(`Webhook rejected message: ${JSON.stringify(result)}`);
    } else {
      console.log(`Webhook accepted signal: ${JSON.stringify(result)}`);
    }
  } catch (err) {
    console.error("Failed to forward message to webhook:", err);
  }
});

client.initialize();
