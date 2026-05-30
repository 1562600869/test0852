const API_BASE = 'http://localhost:8400/api';

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options
    });
    return response.json();
}

function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(tabId).classList.add('active');
        });
    });
}

async function loadMarkets() {
    const markets = await fetchJSON(`${API_BASE}/markets`);
    const tbody = document.querySelector('#marketsTable tbody');
    tbody.innerHTML = markets.map(m => `
        <tr>
            <td>${m.name}</td>
            <td>${m.date}</td>
            <td>${m.location}</td>
            <td>${m.total_booths}</td>
            <td><button class="btn btn-danger" onclick="deleteMarket(${m.id})">删除</button></td>
        </tr>
    `).join('');
    
    updateMarketSelects(markets);
}

function updateMarketSelects(markets) {
    const selects = ['allocationMarket', 'saleMarket', 'reportMarket'];
    selects.forEach(id => {
        const select = document.getElementById(id);
        const current = select.value;
        select.innerHTML = '<option value="">请选择集市</option>' + 
            markets.map(m => `<option value="${m.id}" data-total-booths="${m.total_booths}">${m.name} (${m.date})</option>`).join('');
        select.value = current;
    });
}

async function deleteMarket(id) {
    if (confirm('确定删除此集市？相关分配和销售记录也会被删除。')) {
        await fetchJSON(`${API_BASE}/markets/${id}`, { method: 'DELETE' });
        loadMarkets();
        loadAllocations();
        loadSales();
    }
}

async function loadVendors() {
    const vendors = await fetchJSON(`${API_BASE}/vendors`);
    const tbody = document.querySelector('#vendorsTable tbody');
    tbody.innerHTML = vendors.map(v => `
        <tr>
            <td>${v.name}</td>
            <td>${v.phone}</td>
            <td><span class="category-tag">${v.category}</span></td>
            <td><button class="btn btn-danger" onclick="deleteVendor(${v.id})">删除</button></td>
        </tr>
    `).join('');
    
    updateVendorSelects(vendors);
}

function updateVendorSelects(vendors) {
    const selects = ['allocationVendor', 'saleVendor'];
    selects.forEach(id => {
        const select = document.getElementById(id);
        const current = select.value;
        select.innerHTML = '<option value="">请选择摊主</option>' + 
            vendors.map(v => `<option value="${v.id}">${v.name} - ${v.category}</option>`).join('');
        select.value = current;
    });
}

async function deleteVendor(id) {
    if (confirm('确定删除此摊主？相关分配和销售记录也会被删除。')) {
        await fetchJSON(`${API_BASE}/vendors/${id}`, { method: 'DELETE' });
        loadVendors();
        loadAllocations();
        loadSales();
    }
}

async function loadAllocations() {
    const allocations = await fetchJSON(`${API_BASE}/allocations`);
    const tbody = document.querySelector('#allocationsTable tbody');
    tbody.innerHTML = allocations.map(a => `
        <tr>
            <td>${a.market_name}</td>
            <td>${a.booth_number}</td>
            <td>${a.vendor_name}</td>
            <td><button class="btn btn-danger" onclick="deleteAllocation(${a.id})">删除</button></td>
        </tr>
    `).join('');
}

async function deleteAllocation(id) {
    if (confirm('确定取消此摊位分配？')) {
        await fetchJSON(`${API_BASE}/allocations/${id}`, { method: 'DELETE' });
        loadAllocations();
    }
}

async function loadSales() {
    const sales = await fetchJSON(`${API_BASE}/sales`);
    const tbody = document.querySelector('#salesTable tbody');
    tbody.innerHTML = sales.map(s => `
        <tr>
            <td>${s.market_name}</td>
            <td>${s.vendor_name}</td>
            <td>${(s.amount / 100).toFixed(2)}</td>
            <td>${s.sale_date}</td>
        </tr>
    `).join('');
}

async function loadMarketReport(marketId) {
    if (!marketId) {
        document.getElementById('reportContent').innerHTML = '';
        return;
    }
    
    const data = await fetchJSON(`${API_BASE}/market/${marketId}/details`);
    const { market, vendors, total_sales } = data;
    
    document.getElementById('reportContent').innerHTML = `
        <div class="report-summary">
            <p><strong>集市名称：</strong>${market.name}</p>
            <p><strong>日期：</strong>${market.date}</p>
            <p><strong>地点：</strong>${market.location}</p>
            <p><strong>摊位总数：</strong>${market.total_booths}</p>
            <p><strong>参与摊主数：</strong>${vendors.length}</p>
            <p class="total"><strong>总销售额：</strong>${(total_sales / 100).toFixed(2)} 元</p>
        </div>
        <h3>参与摊主及销售明细</h3>
        <table>
            <thead>
                <tr>
                    <th>摊位号</th>
                    <th>摊主姓名</th>
                    <th>手机</th>
                    <th>主营品类</th>
                    <th>销售额（元）</th>
                </tr>
            </thead>
            <tbody>
                ${vendors.map(v => `
                    <tr>
                        <td>${v.booth_number}</td>
                        <td>${v.name}</td>
                        <td>${v.phone}</td>
                        <td><span class="category-tag">${v.category}</span></td>
                        <td>${(v.total_sales / 100).toFixed(2)}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function initForms() {
    document.getElementById('marketForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            name: document.getElementById('marketName').value,
            date: document.getElementById('marketDate').value,
            location: document.getElementById('marketLocation').value,
            total_booths: parseInt(document.getElementById('marketBooths').value)
        };
        await fetchJSON(`${API_BASE}/markets`, {
            method: 'POST',
            body: JSON.stringify(data)
        });
        e.target.reset();
        loadMarkets();
    });
    
    document.getElementById('vendorForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            name: document.getElementById('vendorName').value,
            phone: document.getElementById('vendorPhone').value,
            category: document.getElementById('vendorCategory').value
        };
        await fetchJSON(`${API_BASE}/vendors`, {
            method: 'POST',
            body: JSON.stringify(data)
        });
        e.target.reset();
        loadVendors();
    });
    
    document.getElementById('allocationForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const marketSelect = document.getElementById('allocationMarket');
        const selectedOption = marketSelect.options[marketSelect.selectedIndex];
        const totalBooths = selectedOption ? parseInt(selectedOption.dataset.totalBooths) || 0 : 0;
        const boothNumber = parseInt(document.getElementById('allocationBooth').value);
        if (isNaN(boothNumber) || boothNumber < 1 || boothNumber > totalBooths) {
            alert(`摊位号必须在1到${totalBooths}之间`);
            return;
        }
        const data = {
            market_id: parseInt(marketSelect.value),
            booth_number: boothNumber,
            vendor_id: parseInt(document.getElementById('allocationVendor').value)
        };
        const result = await fetchJSON(`${API_BASE}/allocations`, {
            method: 'POST',
            body: JSON.stringify(data)
        });
        if (result.success) {
            e.target.reset();
            loadAllocations();
        } else {
            alert(result.error || '分配失败');
        }
    });
    
    document.getElementById('saleForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const amount = parseInt(document.getElementById('saleAmount').value);
        if (isNaN(amount) || amount < 0) {
            alert('销售额必须为非负整数');
            return;
        }
        const data = {
            market_id: parseInt(document.getElementById('saleMarket').value),
            vendor_id: parseInt(document.getElementById('saleVendor').value),
            amount: amount,
            sale_date: document.getElementById('saleDate').value
        };
        const result = await fetchJSON(`${API_BASE}/sales`, {
            method: 'POST',
            body: JSON.stringify(data)
        });
        if (result.success) {
            e.target.reset();
            loadSales();
        } else {
            alert(result.error || '录入失败');
        }
    });
    
    document.getElementById('reportMarket').addEventListener('change', (e) => {
        loadMarketReport(e.target.value);
    });
}

async function init() {
    initTabs();
    initForms();
    
    await Promise.all([
        loadMarkets(),
        loadVendors(),
        loadAllocations(),
        loadSales()
    ]);
    
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('marketDate').value = today;
    document.getElementById('saleDate').value = today;
}

init();
