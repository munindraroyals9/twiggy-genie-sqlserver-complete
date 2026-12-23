import React, { useState } from "react";

const API = "https://twiggy-genie-sqlserver-complete.onrender.com";
export default function App() {
  const [token, setToken] = useState(localStorage.getItem("twiggy_token") || "");
  const [city, setCity] = useState("Bengaluru");
  const [diet, setDiet] = useState("veg");
  const [budget, setBudget] = useState(500);
  const [allergens, setAllergens] = useState("");
  const [address, setAddress] = useState("");
  const [message, setMessage] = useState("");
  const [restaurants, setRestaurants] = useState([]);
  const [cart, setCart] = useState(null);
  const [trace, setTrace] = useState([]);

  async function request(path, method="GET", body) {
    const res = await fetch(API + path, {method, headers: {
      "Content-Type": "application/json", ...(token ? {Authorization: `Bearer ${token}`} : {})
    }, ...(body ? {body: JSON.stringify(body)} : {})});
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    return data;
  }
  async function createEvalUser() {
    try {
      const data = await request("/api/eval/token", "POST", {
        diet, city, budget: Number(budget),
        allergens: allergens.split(",").map(x=>x.trim()).filter(Boolean),
        delivery_address: address
      });
      setToken(data.token); localStorage.setItem("twiggy_token", data.token);
      setMessage("Signed in with a fresh evaluation profile.");
    } catch(e) { setMessage(e.message); }
  }
  async function findRestaurants() {
    try {
      const data = await request(`/api/restaurants?city=${encodeURIComponent(city)}`);
      setRestaurants(data); setTrace(t=>[...t, "search_restaurants"]);
    } catch(e) { setMessage(e.message); }
  }
  async function addDish(id) {
    try {
      const data = await request("/api/cart/items", "POST", {dish_id:id, quantity:1});
      setCart(data); setTrace(t=>[...t, `add_to_cart(${id})`]);
      setMessage("Added to cart.");
    } catch(e) { setMessage(e.message); }
  }
  async function viewCart() {
    try { const data=await request("/api/cart"); setCart(data); setTrace(t=>[...t,"view_cart"]); }
    catch(e){setMessage(e.message);}
  }
  async function chatAction() {
    const text=message.toLowerCase();
    if (!token) { setMessage("Create a demo profile first."); return; }
    if (text.includes("cart")) await viewCart();
    else { setMessage("I can search restaurants, add a dish by ID, or show your cart. For ordering, use the backend preview-and-confirm flow; I will never order without your explicit yes."); }
  }
  return <main>
    <header><div><span className="logo">✦</span><span className="brand">twiggy <b>genie</b></span></div><span className="pill">MCP FOOD COMMERCE</span></header>
    <section className="hero"><div><p className="eyebrow">YOUR AI FOOD COMPANION</p><h1>Cravings, meet<br/><em>conversation.</em></h1><p className="sub">Explore restaurants, discover dishes and manage your cart with a safety-first AI ordering workflow.</p></div><div className="hero-art">🍜<span>✦</span></div></section>
    <section className="layout">
      <div className="panel profile"><h2>Your food profile</h2><label>City</label><select value={city} onChange={e=>setCity(e.target.value)}>{["Bengaluru","Mumbai","Delhi","Hyderabad","Chennai","Pune"].map(x=><option>{x}</option>)}</select>
        <label>Diet</label><select value={diet} onChange={e=>setDiet(e.target.value)}>{["veg","jain","eggetarian","nonveg"].map(x=><option>{x}</option>)}</select>
        <label>Allergens <small>(comma separated)</small></label><input value={allergens} onChange={e=>setAllergens(e.target.value)} placeholder="peanut, dairy"/>
        <label>Budget (₹)</label><input type="number" value={budget} onChange={e=>setBudget(e.target.value)}/>
        <label>Delivery address</label><textarea value={address} onChange={e=>setAddress(e.target.value)} placeholder="Enter delivery address"/>
        <button onClick={createEvalUser}>Create evaluation profile</button>
        <small className="muted">{token ? "Authenticated session active" : "Create a profile to enable API actions."}</small>
      </div>
      <div className="panel discovery"><div className="row"><h2>Discover restaurants</h2><button className="secondary" onClick={findRestaurants}>Search</button></div>
        {!restaurants.length && <div className="empty">🍽️<p>Search restaurants in your city to get started.</p></div>}
        <div className="restaurant-list">{restaurants.map(r=><article key={r.id}><div><b>{r.name}</b><p>{r.cuisine} · {r.city} · ★ {r.rating}</p><small>{r.is_open?"Open":"Closed"} · Price band {r.price_band}</small></div><button className="tiny" onClick={async()=>{try{const m=await request(`/api/restaurants/${r.id}/menu`);setTrace(t=>[...t,`get_menu(${r.id})`]);setMessage(`${m.restaurant_name}: menu loaded. Add a dish using its dish ID.`);setRestaurants(old=>old.map(x=>x.id===r.id?{...x,menu:m.dishes}:x));}catch(e){setMessage(e.message)}}}>Menu</button>{r.menu&&<div className="menu">{r.menu.map(d=><div className="dish" key={d.id}><span>{d.name}<small>{d.id} · {d.veg_type} · ₹{d.price}</small></span><button className="tiny" onClick={()=>addDish(d.id)}>Add</button></div>)}</div>}</article>)}</div>
      </div>
      <div className="panel chat"><h2>Genie chat</h2><div className="bubble">Hi! Tell me what you're craving. I'll respect your diet and allergen profile, and always ask before placing an order.</div><div className="chatbar"><input value={message} onChange={e=>setMessage(e.target.value)} placeholder="Try: show my cart"/><button onClick={chatAction}>Send</button></div><small className="muted">Demo chat UI. Connect an LLM agent to enable natural-language tool orchestration.</small></div>
      <div className="panel cart"><div className="row"><h2>Your cart</h2><button className="secondary" onClick={viewCart}>Refresh</button></div>{!cart?.items?.length?<div className="empty">🛍️<p>Your cart is waiting for something delicious.</p></div>:<>{cart.items.map(i=><div className="dish"><span>{i.name}<small>{i.quantity} × ₹{i.unit_price}</small></span><b>₹{i.line_total}</b></div>)}<div className="total"><span>Total</span><b>₹{cart.total}</b></div><p className="muted">Ordering requires preview, explicit confirmation and a valid confirmation ID.</p></>}</div>
      <div className="panel trace"><h2>Tool activity</h2>{trace.length?trace.slice(-8).reverse().map((x,i)=><div className="trace-item"><span className="dot"></span><code>{x}</code><small>called</small></div>):<p className="muted">MCP tool calls will appear here.</p>}</div>
    </section>
    {message && <div className="toast" role="status">{message}</div>}
    <footer>Twiggy Genie · AI-powered food commerce · Built with safety at the core</footer>
  </main>;
}
