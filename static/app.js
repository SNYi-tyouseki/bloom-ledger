'use strict';
const $ = selector => document.querySelector(selector);
const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const money = value => new Intl.NumberFormat('en-US', {style:'currency',currency:'CNY'}).format(value / 100);
const tiers = {Standard:100,Member:90,Platinum:80,Gold:70};
let state = {flowers:[],customers:[],orders:[]}, page = 'overview', cart = {}, customerId = '', search = '', busy = false;
const labels = {overview:'Overview',inventory:'Flower inventory',sales:'New sale',customers:'Customers',orders:'Order history'};
function notice(message, error = false) { $('#notice').textContent = message; $('#notice').className = error ? 'error' : ''; }
async function request(url, data) {
  const response = await fetch(url, data === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed. Please try again.');
  return result;
}
async function refresh() { state = await request('/api/state'); render(); }
const heading = (title, subtitle, action = '') => `<div class="page-heading"><div><div class="eyebrow">Your everyday, in bloom</div><h1>${title}</h1><p class="subtle">${subtitle}</p></div>${action}</div>`;
const badge = flower => `<span class="badge ${flower.stock < 10 ? 'low' : ''}">${flower.stock === 0 ? 'Out of stock' : flower.stock < 10 ? 'Low stock' : 'In stock'}</span>`;
function flowerTable(flowers, edit = false) {
  return `<div class="table-wrap"><table><thead><tr><th>Flower</th><th>Price</th><th>Stock</th><th>Status</th>${edit ? '<th>Action</th>' : ''}</tr></thead><tbody>${flowers.map(f => `<tr><td><div class="flower-name"><span class="flower-mark" aria-hidden="true">✿</span><span>${escapeHtml(f.name)}<br><small class="subtle">${escapeHtml(f.category)}</small></span></div></td><td>${money(f.price)}</td><td>${f.stock}</td><td>${badge(f)}</td>${edit ? `<td><button data-edit="${f.id}">Edit</button></td>` : ''}</tr>`).join('')}</tbody></table>${flowers.length ? '' : '<p class="empty">No flowers found. Try a different search.</p>'}</div>`;
}
function ordersTable(orders) {
  return orders.length ? `<div class="table-wrap"><table><thead><tr><th>Order</th><th>Customer / items</th><th>Total</th><th>Date (UTC)</th></tr></thead><tbody>${orders.map(o => `<tr><td>#${String(o.id).padStart(4,'0')}</td><td>${escapeHtml(o.customer)} <span class="badge">${escapeHtml(o.tier)}</span><div class="order-lines">${o.items.map(i => `${i.quantity} × ${escapeHtml(i.name)}`).join(', ')}</div></td><td>${money(o.total)}</td><td>${escapeHtml(o.created.replace('T',' ').replace('Z',''))}</td></tr>`).join('')}</tbody></table></div>` : '<div class="empty">A fresh start.<br>Your completed sales will appear here.</div>';
}
function overview() {
  const low = state.flowers.filter(f => f.stock < 10);
  return heading('A little room to flourish.', 'A thoughtful overview of your flower shop.', '<button class="primary" data-go="sales">+ New sale</button>') + `<div class="hero"><div class="hero-copy"><div class="eyebrow">THE DAILY EDIT</div><h2>Beautiful flowers.<br>Beautifully managed.</h2><p>Keep your stems in stock, your customers close, and every little detail in order.</p><button data-go="inventory">Explore your inventory ↗</button></div><div class="garden" aria-hidden="true"><span>✿</span><span>✿</span></div></div><div class="stats"><div class="stat"><label>Total revenue</label><strong>${money(state.orders.reduce((n,o) => n+o.total,0))}</strong><small>All completed sales</small></div><div class="stat"><label>Completed orders</label><strong>${state.orders.length}</strong><small>Every bouquet accounted for</small></div><div class="stat"><label>Flowers in stock</label><strong>${state.flowers.reduce((n,f) => n+f.stock,0)}</strong><small>Across ${state.flowers.length} varieties</small></div><div class="stat"><label>Customer community</label><strong>${state.customers.length}</strong><small>Growing with every visit</small></div></div><div class="two-col"><div class="panel"><div class="panel-title"><h2>Recent orders</h2><button data-go="orders">View all ↗</button></div>${ordersTable(state.orders.slice(0,4))}</div><div class="panel"><div class="panel-title"><h2>A little attention</h2><span class="badge low">${low.length} low stock</span></div><p class="subtle">Keep your favorites ready for their next home.</p>${low.map(f => `<div class="summary-row"><span>${escapeHtml(f.name)}</span><b>${f.stock} left</b></div>`).join('') || '<p>All flowers are well stocked.</p>'}</div></div>`;
}
function inventory() {
  return heading('The flower collection.', 'Manage your varieties, prices, and available stock.', '<button class="primary" id="add-flower">+ Add flower</button>') + `<div class="panel"><div class="toolbar"><input id="search" aria-label="Search flowers" placeholder="Search flowers or categories…" value="${escapeHtml(search)}"></div><div id="inventory-results">${flowerTable(filtered(),true)}</div></div>`;
}
function filtered() { return state.flowers.filter(f => (f.name+' '+f.category).toLowerCase().includes(search.toLowerCase())); }
function sales() {
  return heading('Make someone’s day.', 'Build a bouquet order and apply membership savings.') + `<div class="two-col"><div class="cards">${state.flowers.map(f => `<article class="product"><div class="product-art" aria-hidden="true">✿</div><div class="product-body"><div class="eyebrow">${escapeHtml(f.category)}</div><h3>${escapeHtml(f.name)}</h3><p>${money(f.price)} <span class="subtle">/ arrangement</span></p><p class="subtle">${f.stock} available</p><button data-add="${f.id}" ${f.stock === 0 ? 'disabled' : ''}>+ Add to order</button></div></article>`).join('')}</div><div class="panel"><h2>The current order</h2><label>Customer<select id="sale-customer"><option value="">Walk-in customer · Standard</option>${state.customers.map(c => `<option value="${c.id}" ${String(c.id) === customerId ? 'selected' : ''}>${escapeHtml(c.name)} · ${escapeHtml(c.tier)}</option>`).join('')}</select></label><div id="cart"></div></div></div>`;
}
function renderCart() {
  const entries = Object.entries(cart).map(([id,quantity]) => ({flower:state.flowers.find(f => f.id === Number(id)),quantity}));
  const subtotal = entries.reduce((sum,item) => sum + item.flower.price * item.quantity,0);
  const customer = state.customers.find(c => String(c.id) === customerId);
  const rate = tiers[customer?.tier || 'Standard'];
  const total = Math.floor((subtotal*rate+50)/100);
  $('#cart').innerHTML = entries.map(({flower:f,quantity:q}) => `<div class="cart-row"><div>${escapeHtml(f.name)}<small>${money(f.price)} each</small></div><input aria-label="Quantity for ${escapeHtml(f.name)}" type="number" min="1" max="${f.stock}" value="${q}" data-quantity="${f.id}"><button data-remove="${f.id}" aria-label="Remove ${escapeHtml(f.name)}">×</button></div>`).join('') + (entries.length ? '' : '<p class="empty">Your next beautiful order starts here.<br>Add a flower from the collection.</p>') + `<div class="summary-row"><span>Subtotal</span><span>${money(subtotal)}</span></div><div class="summary-row"><span>Membership savings (${100-rate}%)</span><span>−${money(subtotal-total)}</span></div><div class="summary-row total"><span>Total</span><span>${money(total)}</span></div><button class="primary" id="checkout" ${!entries.length || busy ? 'disabled' : ''}>${busy ? 'Completing sale…' : 'Complete sale →'}</button><p class="subtle">Local sales record only. No payment is processed.</p>`;
}
function customers() {
  return heading('Good things grow together.', 'Create customer profiles and reward every return visit.') + `<div class="two-col"><div class="cards">${state.customers.map(c => `<article class="customer-card"><span class="badge">${escapeHtml(c.tier)}</span><h3>${escapeHtml(c.name)}</h3><p class="subtle">${100-tiers[c.tier]}% off every order</p></article>`).join('')}</div><div class="panel"><h2>Welcome someone new</h2><form id="customer-form"><label>Customer name<input name="name" required maxlength="80" placeholder="Full name"></label><label>Membership<select name="tier">${Object.entries(tiers).map(([tier,rate]) => `<option value="${tier}">${tier} · ${100-rate}% discount</option>`).join('')}</select></label><button class="primary">Add customer</button></form></div></div>`;
}
function render() {
  $('#breadcrumb').textContent = labels[page].toUpperCase();
  document.querySelectorAll('nav button').forEach(b => { b.classList.toggle('active',b.dataset.page === page); if (b.dataset.page === page) b.setAttribute('aria-current','page'); else b.removeAttribute('aria-current'); });
  $('#content').innerHTML = ({overview,inventory,sales,customers,orders:() => heading('Every order, remembered.', 'A lasting record of sales, savings, and flowers sent home.') + `<div class="panel">${ordersTable(state.orders)}</div>`})[page]();
  $('#content').setAttribute('aria-busy','false');
  if (page === 'sales') renderCart();
}
function editFlower(id) {
  const f = state.flowers.find(f => f.id === id);
  const form = $('#flower-form'); form.reset();
  for (const key of ['id','name','category','price','stock']) form.elements[key].value = f ? (key === 'price' ? (f.price/100).toFixed(2) : f[key]) : '';
  $('#flower-title').textContent = f ? 'Edit flower' : 'Add a flower'; $('#form-error').textContent = ''; $('#flower-dialog').showModal();
}
document.addEventListener('click', async event => {
  const b = event.target.closest('button'); if (!b) return;
  try {
    if (b.dataset.page || b.dataset.go) { page = b.dataset.page || b.dataset.go; notice(''); render(); }
    if (b.id === 'add-flower' || b.dataset.edit) editFlower(Number(b.dataset.edit));
    if (b.id === 'close-dialog') $('#flower-dialog').close();
    if (b.dataset.add) { const id = b.dataset.add; const f = state.flowers.find(f => f.id === Number(id)); if ((cart[id] || 0) >= f.stock) throw new Error('All available stock is already in this order.'); cart[id] = (cart[id] || 0)+1; renderCart(); }
    if (b.dataset.remove) { delete cart[b.dataset.remove]; renderCart(); }
    if (b.id === 'checkout' && !busy) {
      busy = true; renderCart();
      let result;
      try { result = await request('/api/orders',{customer_id:customerId ? Number(customerId) : null,items:Object.entries(cart).map(([id,q]) => ({flower_id:Number(id),quantity:q}))}); }
      finally { busy = false; if ($('#cart')) renderCart(); }
      cart = {}; page = 'orders'; await refresh(); notice(`Order #${result.id} completed. Total: ${money(result.total)}.`);
    }
  } catch (error) { notice(error.message,true); }
});
document.addEventListener('input', event => {
  if (event.target.id === 'search') { search = event.target.value; $('#inventory-results').innerHTML = flowerTable(filtered(),true); }
});
document.addEventListener('change', event => {
  if (event.target.id === 'sale-customer') { customerId = event.target.value; renderCart(); }
  if (event.target.dataset.quantity) {
    const id = event.target.dataset.quantity, quantity = Number(event.target.value), flower = state.flowers.find(f => f.id === Number(id));
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > flower.stock) notice('Choose a whole quantity within available stock.',true);
    else cart[id] = quantity;
    renderCart();
  }
});
$('#flower-form').addEventListener('submit', async event => {
  event.preventDefault(); const button = event.target.querySelector('[type="submit"]'); button.disabled = true;
  try { const data = Object.fromEntries(new FormData(event.target)); if (!data.id) delete data.id; await request('/api/flowers',data); $('#flower-dialog').close(); await refresh(); notice('Flower saved successfully.'); }
  catch(error) { $('#form-error').textContent = error.message; }
  finally { button.disabled = false; }
});
document.addEventListener('submit', async event => {
  if (event.target.id !== 'customer-form') return;
  event.preventDefault(); const button = event.target.querySelector('button'); button.disabled = true;
  try { await request('/api/customers',Object.fromEntries(new FormData(event.target))); await refresh(); notice('Customer added successfully.'); }
  catch(error) { notice(error.message,true); button.disabled = false; }
});
refresh().catch(error => { $('#content').textContent = 'Unable to load the workspace. Check that the server is running, then reload.'; notice(error.message,true); });
