let buildIds = {
    cpu: null,
    motherboard: null,
    ram: null,
    gpu: null,
    storage: null,
    power_supply: null,
    case: null,
    cooler: null,
};

let buildNames = { ...buildIds };
let buildPrices = { ...buildIds };

let techSpecs = {
    socket: null,
    totalTDP: 50,
    gpuLength: 0,
    maxCpuHeight: 0,
    moboFormFactor: "ATX",
    cpuScore: 0,
    gpuScore: 0,
};

// --- UTILS ---
function filterList(listId, inputElement) {
    const searchText = inputElement.value.toLowerCase();
    const container = document.getElementById(listId);
    // Szukamy po nowej klasie product-card
    const cards = container.getElementsByClassName('col-md-3');

    for (let card of cards) {
        const title = card.querySelector('.card-title').innerText.toLowerCase();
        card.style.display = title.includes(searchText) ? "" : "none";
    }
}

function sortList(listId, order) {
    const container = document.getElementById(listId);
    const cards = Array.from(container.getElementsByClassName('col-md-3'));

    cards.sort((a, b) => {
        const priceA = parseFloat(a.querySelector('.price-tag').innerText);
        const priceB = parseFloat(b.querySelector('.price-tag').innerText);
        return order === 'asc' ? priceA - priceB : priceB - priceA;
    });

    container.innerHTML = '';
    cards.forEach(card => container.appendChild(card));
}

function nextStep(currentSectionId, nextSectionId, nextLoaderFunc) {
    const nextSec = document.getElementById(nextSectionId);
    nextSec.style.display = "block";
    if (nextLoaderFunc) nextLoaderFunc();
    setTimeout(() => {
        nextSec.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);
}

function getImg(url) {
    return url ? url : "https://via.placeholder.com/200x150?text=Brak+Zdjecia";
}

// --- NOWE PODSUMOWANIE (Fix nakładania) ---
function updateSummary() {
    let total = 0;
    Object.values(buildPrices).forEach((p) => {
        if (p) total += parseFloat(p);
    });
    document.getElementById("total-price").innerText = total.toFixed(2) + " PLN";

    const list = document.getElementById("summary-list");
    list.innerHTML = "";

    const labels = {
        cpu: { name: "Procesor", icon: "bi-cpu" },
        motherboard: { name: "Płyta Główna", icon: "bi-motherboard" },
        ram: { name: "RAM", icon: "bi-memory" },
        gpu: { name: "Grafika", icon: "bi-gpu-card" },
        storage: { name: "Dysk", icon: "bi-hdd" },
        power_supply: { name: "Zasilacz", icon: "bi-plug" },
        case: { name: "Obudowa", icon: "bi-pc" },
        cooler: { name: "Chłodzenie", icon: "bi-fan" },
    };

    let hasItems = false;
    for (const [key, name] of Object.entries(buildNames)) {
        if (name) {
            hasItems = true;
            list.innerHTML += `
                <li class="list-group-item summary-item bg-transparent">
                    <div class="summary-label">
                        <i class="bi ${labels[key].icon} me-2 text-primary"></i> ${labels[key].name}
                    </div>
                    <div class="summary-value">
                        ${name}
                    </div>
                </li>`;
        }
    }

    if (!hasItems) {
        list.innerHTML = '<li class="list-group-item bg-transparent text-muted text-center small py-4 border-0">Twój koszyk jest pusty.<br>Wybierz procesor, aby zacząć.</li>';
    }
}

// --- WALIDACJA ---
async function validateBuild() {
    const errorBox = document.getElementById("validation-errors");
    if(!errorBox) return;

    errorBox.innerHTML = "";
    errorBox.style.display = "none";

    const getCookie = (name) => {
        let value = "; " + document.cookie;
        let parts = value.split("; " + name + "=");
        if (parts.length === 2) return parts.pop().split(";").shift();
    };

    try {
        const res = await fetch("/api/validate-build/", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
            body: JSON.stringify(buildIds),
        });
        const result = await res.json();

        if (!result.is_valid || result.warnings.length > 0) {
            errorBox.style.display = "block";
            let html = "";
            result.errors.forEach(err => {
                html += `<div class="alert alert-danger d-flex align-items-center mb-2 py-2 shadow-sm border-danger">
                            <i class="bi bi-exclamation-triangle-fill me-3 fs-4"></i> <div>${err}</div>
                         </div>`;
            });
            result.warnings.forEach(warn => {
                html += `<div class="alert alert-warning d-flex align-items-center mb-2 py-2 shadow-sm border-warning">
                            <i class="bi bi-info-circle-fill me-3 fs-4"></i> <div>${warn}</div>
                         </div>`;
            });
            errorBox.innerHTML = html;
        }
    } catch (error) {
        console.error("Błąd walidacji:", error);
    }
}

// --- 1. CPU ---
async function loadCPUs() {
    const res = await fetch("/api/cpus/");
    const data = await res.json();
    const div = document.getElementById("cpu-list");
    div.innerHTML = "";

    data.forEach((item) => {
        const tdp = item.tdp || 65;
        const score = item.single_thread_score || 0;

        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title text-primary">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-primary">Score: ${score}</span>
                            <span class="badge bg-dark border border-secondary">${item.socket}</span>
                        </div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>Rdzenie: <b>${item.cores}</b></li>
                            <li>Taktowanie: <b>${item.clock_speed} GHz</b></li>
                            <li>TDP: <b>${tdp} W</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-primary w-100 mt-auto" 
                            onclick="selectCPU(${item.id}, '${item.name}', ${item.price}, '${item.socket}', ${tdp}, ${score})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectCPU(id, name, price, socket, tdp, score) {
    buildIds.cpu = id;
    buildNames.cpu = name;
    buildPrices.cpu = price;
    techSpecs.socket = socket;
    techSpecs.totalTDP = tdp + 50; 
    techSpecs.cpuScore = score;
    updatePerformanceBar();
    updateSummary();
    validateBuild();
    nextStep("cpu-section", "mobo-section", () => loadMobos(socket));
}

// --- 2. MOBO ---
async function loadMobos(socketRaw) {
    const res = await fetch("/api/motherboards/");
    const data = await res.json();
    const div = document.getElementById("mobo-list");
    div.innerHTML = "";

    // Normalizacja socketa z CPU (np. "LGA1700" -> "1700")
    // Usuwamy "SOCKET", "LGA" i spacje
    const socketClean = socketRaw.toUpperCase().replace("SOCKET", "").replace("LGA", "").trim();

    const valid = data.filter((m) => {
        // Normalizacja socketa z Płyty (np. "Socket 1700" -> "1700")
        const moboSocketClean = m.socket.toUpperCase().replace("SOCKET", "").replace("LGA", "").trim();
        
        // Porównujemy czyste wartości (np. czy "1700" == "1700")
        return moboSocketClean === socketClean;
    });
    
    if (valid.length === 0)
        div.innerHTML = '<div class="col-12"><p class="text-danger fw-bold">Brak płyt pasujących do tego procesora!</p></div>';

    valid.forEach((item) => {
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-success">${item.chipset}</span>
                            <span class="badge bg-dark border border-secondary">${item.form_factor}</span>
                        </div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>RAM: <b>${item.ram_type}</b> (Sloty: ${item.ram_slots})</li>
                            <li>M.2: <b>${item.m2_slots || 0} szt.</b></li> 
                            <li>Socket: <b>${item.socket}</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-success w-100 mt-auto" 
                            onclick="selectMobo(${item.id}, '${item.name}', ${item.price}, '${item.ram_type}', '${item.form_factor}')">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}
function selectMobo(id, name, price, ramType, formFactor) {
    buildIds.motherboard = id;
    buildNames.motherboard = name;
    buildPrices.motherboard = price;
    techSpecs.moboFormFactor = formFactor;
    updateSummary();
    validateBuild();
    nextStep("mobo-section", "ram-section", () => loadRAM(ramType));
}

// --- 3. RAM ---
async function loadRAM(type) {
    const res = await fetch("/api/rams/");
    const data = await res.json();
    const div = document.getElementById("ram-list");
    div.innerHTML = "";
    const valid = data.filter((r) => r.ram_type === type);
    valid.forEach((item) => {
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title fw-bold">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-warning text-dark">${item.capacity_gb} GB</span>
                            <span class="badge bg-secondary">${item.ram_type}</span>
                        </div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>Taktowanie: <b>${item.frequency} MHz</b></li>
                            <li>Moduły: <b>${item.modules_count} szt.</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-warning text-white w-100 mt-auto" 
                            onclick="selectRAM(${item.id}, '${item.name}', ${item.price})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectRAM(id, name, price) {
    buildIds.ram = id;
    buildNames.ram = name;
    buildPrices.ram = price;
    updateSummary();
    validateBuild();
    nextStep("ram-section", "gpu-section", loadGPUs);
}

// --- 4. GPU ---
async function loadGPUs() {
    const res = await fetch("/api/gpus/");
    const data = await res.json();
    const div = document.getElementById("gpu-list");
    div.innerHTML = "";

    data.forEach((item) => {
        const tdp = item.tdp || 200;
        const score = item.g3d_mark || 0;
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title text-danger">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-danger">Score: ${score}</span>
                            <span class="badge bg-dark border border-secondary">${item.vram_gb} GB VRAM</span>
                        </div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>Długość: <b>${item.length_mm} mm</b></li>
                            <li>TDP: <b>${tdp} W</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-danger w-100 mt-auto" 
                            onclick="selectGPU(${item.id}, '${item.name}', ${item.price}, ${item.length_mm}, ${tdp}, ${score})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectGPU(id, name, price, length, tdp, score) {
    buildIds.gpu = id;
    buildNames.gpu = name;
    buildPrices.gpu = price;
    techSpecs.gpuLength = length;
    techSpecs.totalTDP += tdp; 
    techSpecs.gpuScore = score;
    updatePerformanceBar();
    updateSummary();
    validateBuild();
    nextStep("gpu-section", "storage-section", loadStorage);
}

// --- 5. STORAGE ---
async function loadStorage() {
    const res = await fetch("/api/storage/");
    const data = await res.json();
    const div = document.getElementById("storage-list");
    div.innerHTML = "";
    data.forEach((item) => {
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-info text-dark">${item.storage_type}</span>
                        </div>
                        <p class="card-text small flex-grow-1">Pojemność: <b>${item.capacity_gb} GB</b></p>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-info text-white w-100 mt-auto" 
                            onclick="selectStorage(${item.id}, '${item.name}', ${item.price})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectStorage(id, name, price) {
    buildIds.storage = id;
    buildNames.storage = name;
    buildPrices.storage = price;
    updateSummary();
    validateBuild();
    nextStep("storage-section", "psu-section", loadPSU);
}

// --- 6. PSU ---
async function loadPSU() {
    document.getElementById("current-watts-display").innerText = techSpecs.totalTDP;
    const res = await fetch("/api/powersupply/");
    const data = await res.json();
    const div = document.getElementById("psu-list");
    div.innerHTML = "";
    data.forEach((item) => {
        const isSafe = item.power_watts >= techSpecs.totalTDP;
        const borderClass = isSafe ? "border-success" : "border-danger";
        const btnClass = isSafe ? "btn-outline-secondary" : "btn-outline-danger";
        
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100 ${borderClass}" style="${isSafe ? "" : "opacity: 0.7"}">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-secondary">${item.power_watts} W</span>
                            <span class="badge bg-dark border border-secondary">${item.efficiency_rating}</span>
                        </div>
                        <p class="small text-muted mb-1 flex-grow-1">Standard: ${item.standard}</p>
                        ${!isSafe ? '<div class="text-danger small fw-bold mt-1">⚠️ Za słaby!</div>' : ''}
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn ${btnClass} text-white w-100 mt-auto" 
                            onclick="selectPSU(${item.id}, '${item.name}', ${item.price})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectPSU(id, name, price) {
    buildIds.power_supply = id;
    buildNames.power_supply = name;
    buildPrices.power_supply = price;
    updateSummary();
    validateBuild();
    nextStep("psu-section", "case-section", loadCase);
}

// --- 7. CASE ---
async function loadCase() {
    document.getElementById("gpu-len-display").innerText = techSpecs.gpuLength;
    const res = await fetch("/api/cases/");
    const data = await res.json();
    const div = document.getElementById("case-list");
    div.innerHTML = "";
    const valid = data.filter((c) => c.max_gpu_length >= techSpecs.gpuLength);

    if (valid.length === 0) {
        div.innerHTML = `<div class="alert alert-danger">Brak pasujących obudów (Karta graficzna jest za długa)!</div>`;
    }

    valid.forEach((item) => {
        const cType = item.case_type || "Midi Tower";
        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title">${item.name}</h6>
                        <div class="mb-2">
                            <span class="badge bg-dark border border-secondary">${cType}</span>
                        </div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>Max GPU: <b>${item.max_gpu_length} mm</b></li>
                            <li>Max Cooler: <b>${item.max_cpu_cooler_height} mm</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-outline-light w-100 mt-auto" 
                            onclick="selectCase(${item.id}, '${item.name}', ${item.price}, ${item.max_cpu_cooler_height})">
                            Wybierz
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectCase(id, name, price, maxCpuH) {
    buildIds.case = id;
    buildNames.case = name;
    buildPrices.case = price;
    techSpecs.maxCpuHeight = maxCpuH || 0; 
    updateSummary();
    validateBuild();
    nextStep("case-section", "cooler-section", loadCooler);
}

// --- 8. COOLER ---
// --- 8. COOLER (Poprawione filtrowanie Intela) ---
// --- 8. COOLER (Naprawiona logika "Smart Match") ---
async function loadCooler() {
    // 1. Wyświetlenie informacji w pasku
    const rawSocket = techSpecs.socket || "";
    document.getElementById("cpu-socket-display").innerText = rawSocket || "Nie wybrano";
    
    const heightDisplay = document.getElementById("case-h-display");
    heightDisplay.innerText = techSpecs.maxCpuHeight > 0 ? techSpecs.maxCpuHeight + " mm" : "---";

    // 2. Pobranie danych
    const res = await fetch("/api/coolers/");
    const data = await res.json();
    const div = document.getElementById("cooler-list");
    div.innerHTML = "";

    // 3. INTELIGENTNE WYKRYWANIE KLUCZA SOCKETU
    // Zamiast czyścić wszystko, szukamy konkretnej frazy, która musi pasować
    let searchKey = rawSocket.toUpperCase();

    if (searchKey.includes("1700")) searchKey = "1700";
    else if (searchKey.includes("1200")) searchKey = "1200";
    else if (searchKey.includes("115")) searchKey = "115"; // Łapie 1150, 1151, 1155
    else if (searchKey.includes("AM5")) searchKey = "AM5";
    else if (searchKey.includes("AM4")) searchKey = "AM4";
    
    // Debugowanie w konsoli (wciśnij F12 w przeglądarce, zakładka Console, żeby to zobaczyć)
    console.log("--- DEBUG CHŁODZENIA ---");
    console.log("Procesor Socket (Raw):", rawSocket);
    console.log("Szukamy frazy:", searchKey);

    const valid = data.filter((c) => {
        // Normalizacja danych z chłodzenia
        const supported = (c.supported_sockets || "").toUpperCase();
        
        // Debug dla pierwszych 3 elementów
        // console.log(`Cooler: ${c.name}, Sockets: ${supported}`);

        // WARUNEK 1: Sprawdź czy socket pasuje
        // Jeśli cooler nie ma listy socketów (pusty string), uznajemy go za uniwersalny (bezpiecznik)
        const socketMatch = supported.includes(searchKey) || supported === "";

        // WARUNEK 2: Sprawdź wysokość (tylko jeśli wybrano obudowę)
        let heightMatch = true;
        if (techSpecs.maxCpuHeight > 0) {
             heightMatch = c.height_mm <= techSpecs.maxCpuHeight;
        }

        return socketMatch && heightMatch;
    });

    if (valid.length === 0) {
        div.innerHTML = `
            <div class="col-12">
                <div class="alert alert-danger">
                    Brak chłodzenia pasującego do: <b>${searchKey}</b> 
                    ${techSpecs.maxCpuHeight > 0 ? `o wys. max <b>${techSpecs.maxCpuHeight} mm</b>` : ''}.
                </div>
            </div>`;
        return;
    }

    valid.forEach((item) => {
        const typeBadge = item.cooling_type === 'AIO' ? 
            '<span class="badge bg-info text-dark">Wodne AiO</span>' : 
            '<span class="badge bg-secondary">Powietrzne</span>';

        div.innerHTML += `
            <div class="col-md-3 mb-3">
                <div class="card product-card h-100">
                    <img src="${getImg(item.image)}" class="card-img-top product-img">
                    <div class="card-body">
                        <h6 class="card-title">${item.name}</h6>
                        <div class="mb-2">${typeBadge}</div>
                        <ul class="list-unstyled small text-muted mb-3 flex-grow-1">
                            <li>Wysokość: <b>${item.height_mm} mm</b></li>
                            <li>Wentylator: <b>${item.fan_size_mm} mm</b></li>
                        </ul>
                        <div class="price-tag mb-2">${item.price} PLN</div>
                        <button class="btn btn-primary w-100 mt-auto" 
                            onclick="selectCooler(${item.id}, '${item.name}', ${item.price})">
                            Wybierz i Zakończ
                        </button>
                    </div>
                </div>
            </div>`;
    });
}

function selectCooler(id, name, price) {
    buildIds.cooler = id;
    buildNames.cooler = name;
    buildPrices.cooler = price;
    updateSummary();
    validateBuild(); 
    document.getElementById("generate-btn").disabled = false;
    alert("🎉 Gratulacje! Skompletowałeś zestaw.");
}

// --- ALGORYTM PASSMARK ---
function updatePerformanceBar() {
    const cpuScore = techSpecs.cpuScore || 0;
    const gpuScore = techSpecs.gpuScore || 0;
    const bar = document.getElementById("performance-bar");
    const text = document.getElementById("performance-text");

    if (cpuScore === 0 && gpuScore === 0) {
        if (bar) bar.style.width = "0%";
        if (text) text.innerText = "---";
        return;
    }

    const REF_CPU_MAX = 5092; const REF_GPU_MAX = 40744;
    let cpuPower = Math.min(cpuScore / REF_CPU_MAX, 1);
    let gpuPower = Math.min(gpuScore / REF_GPU_MAX, 1);

    const resSelect = document.getElementById("resolution-select");
    const resolution = parseInt(resSelect ? resSelect.value : 1440);

    let bottleneck = 0;
    let limitingFactor = "";

    if (resolution === 1080 && gpuPower > cpuPower * 1.15) { bottleneck = (gpuPower - cpuPower) * 100; limitingFactor = "CPU"; }
    else if (resolution === 1440 && gpuPower > cpuPower * 1.3) { bottleneck = (gpuPower - cpuPower * 1.2) * 100; limitingFactor = "CPU"; }
    else if (resolution === 2160 && gpuPower > cpuPower * 2.0) { bottleneck = (gpuPower - cpuPower * 1.8) * 100; limitingFactor = "CPU"; }

    if (cpuPower > gpuPower * 1.5 && resolution >= 1440) {
        bottleneck = (cpuPower - gpuPower) * 50;
        limitingFactor = "GPU";
    }

    bottleneck = Math.max(0, Math.min(95, bottleneck));
    let finalScore = Math.max(5, (gpuPower * 100) - bottleneck);

    if(bar) {
        bar.style.width = finalScore + "%";
        bar.innerText = Math.round(finalScore) + "%";
        bar.className = "progress-bar progress-bar-striped progress-bar-animated";
        if (finalScore > 80) bar.classList.add("bg-success");
        else if (finalScore > 50) bar.classList.add("bg-warning");
        else bar.classList.add("bg-danger");
    }

    if(text) {
        if (limitingFactor === "CPU") text.innerHTML = `<span class="text-danger">Bottleneck CPU (${Math.round(bottleneck)}%)</span>`;
        else if (limitingFactor === "GPU") text.innerHTML = `<span class="text-warning">CPU za mocne</span>`;
        else text.innerHTML = `<span class="text-success">Idealny Balans</span>`;
    }
}

// --- GENEROWANIE PDF ---
async function generatePDF() {
    const btn = document.getElementById("generate-btn");
    const originalText = '<i class="bi bi-file-earmark-pdf-fill me-2"></i> Pobierz PDF';
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Generowanie...';

    const getCookie = (name) => {
        let value = "; " + document.cookie;
        let parts = value.split("; " + name + "=");
        if (parts.length === 2) return parts.pop().split(";").shift();
    };

    try {
        const res = await fetch("/api/generate-pdf/", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
            body: JSON.stringify(buildIds),
        });

        if (res.ok) {
            const blob = await res.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = "Specyfikacja_PC_Master.pdf";
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
            btn.classList.remove('btn-primary');
            btn.classList.add('btn-success');
            btn.innerText = "✅ Gotowe!";
        } else {
            alert("❌ Błąd generowania PDF.");
        }
    } catch (e) {
        console.error(e);
        alert("Błąd połączenia.");
    } finally {
        setTimeout(() => {
            btn.disabled = false;
            btn.classList.remove('btn-success');
            btn.classList.add('btn-primary');
            btn.innerHTML = originalText;
        }, 2000);
    }
}

// START
document.addEventListener('DOMContentLoaded', () => {
    loadCPUs();
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
});