// Same-origin visitor counter: /api/visits (read) and /api/visits?hit=1 (count this visitor).
// Proxies the free Abacus counter so ad-blockers and slow third-party requests don't break the navbar count.
module.exports = async (req, res) => {
  const hit = req.query && req.query.hit === "1";
  res.setHeader("Cache-Control", "no-store");
  let err;
  for (let attempt = 0; attempt < 2; attempt++) {  // the free counter is sometimes slow: one retry
    try {
      const r = await fetch(`https://abacus.jasoncameron.dev/${hit ? "hit" : "get"}/spyder15-job-hunter/visitors`,
                            { signal: AbortSignal.timeout(4500), headers: { "User-Agent": "job-hunter-counter/1.0", "Accept": "application/json" } });
      const d = await r.json();
      return res.status(200).json({ value: typeof d.value === "number" ? d.value : 0 });
    } catch (e) { err = e; }
  }
  res.status(502).json({ error: "counter unavailable", detail: String(err && (err.cause || err.message) || err).slice(0, 200) });
};
