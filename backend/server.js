const express = require("express");
const cors = require("cors");
const { MongoClient } = require("mongodb");
const path = require("path");

const app = express();
app.use(cors());
app.use(express.json());

// Serve frontend
app.use(express.static(path.join(__dirname, "../frontend")));
app.get("/", (req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/index.html"));
});

// ------------------ MongoDB ------------------
const MONGO_URI = "mongodb://localhost:27017";
const DB_NAME = "smartbin";
const COLLECTION = "detections";

let collection;

MongoClient.connect(MONGO_URI)
  .then(client => {
    const db = client.db(DB_NAME);
    collection = db.collection(COLLECTION);
    console.log("🗄️ MongoDB connected");
  })
  .catch(err => console.error(err));

// ------------------ REST API ------------------
app.get("/api/detections", async (req, res) => {
  if (!collection) return res.json([]);
  const data = await collection
    .find({})
    .sort({ timestamp: -1 })
    .limit(100)
    .toArray();
  res.json(data);
});

app.get("/api/stats", async (req, res) => {
  if (!collection) return res.json([]);
  const stats = await collection.aggregate([
    { $group: { _id: "$class_name", count: { $sum: 1 } } }
  ]).toArray();
  res.json(stats);
});

app.get("/api/total", async (req, res) => {
  if (!collection) return res.json({ total: 0 });
  const total = await collection.countDocuments();
  res.json({ total });
});

// ------------------ PORT ------------------
const PORT = 4000;
app.listen(PORT, () => console.log(`🚀 Server running on http://localhost:${PORT}`));
