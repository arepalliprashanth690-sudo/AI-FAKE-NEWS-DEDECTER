import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function App() {
  const [user, setUser] = useState(null);
  const [page, setPage] = useState("home");
  const [notice, setNotice] = useState("");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/api/auth/me").then((data) => setUser(data.user)).catch(() => setUser(null));
  }, []);

  async function authenticate(path, event) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const form = new FormData(event.currentTarget);
      const data = await api(path, {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(form)),
      });
      setUser(data.user || user);
      setPage(data.user ? "detect" : "login");
      setNotice(data.message || "");
    } catch (error) {
      setNotice(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function detect(event) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const data = await api("/api/detect", {
        method: "POST",
        body: JSON.stringify({ news_text: text, source_url: url }),
      });
      setResult(data);
      setPage("result");
    } catch (error) {
      setNotice(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function loadHistory() {
    setPage("history");
    try {
      const data = await api("/api/history");
      setHistory(data.history);
    } catch (error) {
      setNotice(error.message);
    }
  }

  async function logout() {
    await api("/api/auth/logout", { method: "POST" });
    setUser(null);
    setPage("home");
  }

  return (
    <div>
      <nav>
        <button className="brand" onClick={() => setPage("home")}>AI<span>Detector</span></button>
        <div className="nav-links">
          <button onClick={() => setPage("home")}>Home</button>
          <button onClick={() => setPage("about")}>About</button>
          {user ? <>
            <button onClick={() => setPage("detect")}>Detect</button>
            <button onClick={loadHistory}>History</button>
            <button onClick={logout}>Logout</button>
          </> : <>
            <button onClick={() => setPage("login")}>Login</button>
            <button className="primary" onClick={() => setPage("register")}>Register</button>
          </>}
        </div>
      </nav>
      {notice && <div className="notice">{notice}</div>}
      {page === "home" && <main className="hero">
        <span className="eyebrow">NLP • MACHINE LEARNING • ANALYSIS</span>
        <h1>Spot misleading news with <em>AI-assisted analysis.</em></h1>
        <p>Paste article text or a public HTML URL for a transparent confidence indicator.</p>
        <button className="primary" onClick={() => setPage(user ? "detect" : "register")}>Start Detection</button>
        <p className="disclaimer">Predictions are probabilistic indicators, not guaranteed facts. Verify important claims independently.</p>
      </main>}
      {page === "login" && <main className="card"><h1>Login</h1><form onSubmit={(event) => authenticate("/api/auth/login", event)}>
        <label>Email<input name="email" type="email" required /></label>
        <label>Password<input name="password" type="password" required /></label>
        <button className="primary" disabled={busy}>Login</button>
      </form></main>}
      {page === "register" && <main className="card"><h1>Create account</h1><form onSubmit={(event) => authenticate("/api/auth/register", event)}>
        <label>Full name<input name="full_name" required /></label>
        <label>Email<input name="email" type="email" required /></label>
        <label>Password<input name="password" type="password" minLength="8" required /></label>
        <button className="primary" disabled={busy}>Create Account</button>
      </form></main>}
      {page === "detect" && <main className="card wide"><h1>Detect News</h1><form onSubmit={detect}>
        <label>Article text<textarea value={text} onChange={(event) => setText(event.target.value)} minLength="80" required /></label>
        <label>Optional public HTML URL<input value={url} onChange={(event) => setUrl(event.target.value)} type="url" /></label>
        <button className="primary" disabled={busy}>{busy ? "Analysing..." : "Detect News"}</button>
      </form></main>}
      {page === "result" && result && <main className="card wide"><span className="eyebrow">PREDICTION RESULT</span><h1 className={result.prediction.toLowerCase()}>{result.prediction}</h1><strong>{result.confidence}% confidence</strong><p>{result.explanation}</p><button onClick={() => setPage("detect")}>Try Again</button></main>}
      {page === "history" && <main className="card wide"><h1>Detection History</h1>{history.length ? history.map((item) => <div className="history-row" key={item.id}><strong>{item.prediction}</strong><span>{item.confidence * 100}%</span><span>{item.detected_at}</span></div>) : <p>No detections yet.</p>}</main>}
      {page === "about" && <main className="card wide"><h1>About</h1><p>This academic system uses TF-IDF and Logistic Regression to analyse language patterns. It cannot establish factual truth.</p><p>Low-confidence predictions are labelled UNCERTAIN.</p></main>}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
