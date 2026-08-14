let currentDocMode = 'DL'; // 'DL' or 'RC'
let dlFrontFile = null;
let dlBackFile = null;
let rcFrontFile = null;
let rcBackFile = null;
let currentData = null;
let currentActiveImageIndex = 0;

document.addEventListener('DOMContentLoaded', () => {
    setupDLDropzones();
    setupRCDropzones();
});

function onDocTypeDropdownChange(val) {
    switchDocMode(val);
}

function switchDocMode(mode) {
    currentDocMode = mode;
    
    const docSelect = document.getElementById('docTypeSelect');
    if (docSelect && docSelect.value !== mode) {
        docSelect.value = mode;
    }

    const dlSection = document.getElementById('dlUploadSection');
    const rcSection = document.getElementById('rcUploadSection');
    const panelTitle = document.getElementById('uploadPanelTitle');
    const emptyTitle = document.getElementById('emptyStateTitle');
    const emptyDesc = document.getElementById('emptyStateDesc');

    if (mode === 'DL') {
        dlSection.classList.remove('hidden');
        rcSection.classList.add('hidden');
        panelTitle.innerHTML = '<i class="fa-solid fa-cloud-arrow-up"></i> DL Dual-Side Upload';
        emptyTitle.innerText = "Upload Both Sides of Driving Licence";
        emptyDesc.innerText = "You must upload BOTH DL Front Side and DL Back Side images to extract fields.";
    } else {
        rcSection.classList.remove('hidden');
        dlSection.classList.add('hidden');
        panelTitle.innerHTML = '<i class="fa-solid fa-cloud-arrow-up"></i> RC Book Dual-Side Upload';
        emptyTitle.innerText = "Upload Both Sides of RC Book";
        emptyDesc.innerText = "You must upload BOTH RC Front Side and RC Back Side images to extract fields.";
    }

    resetUI();
}

function resetUI() {
    dlFrontFile = null;
    dlBackFile = null;
    rcFrontFile = null;
    rcBackFile = null;
    currentData = null;

    document.getElementById('emptyState').classList.remove('hidden');
    document.getElementById('resultsContent').classList.add('hidden');
    document.getElementById('loader').classList.add('hidden');
    document.getElementById('previewContainer').classList.add('hidden');
    document.getElementById('docTypeBadge').classList.add('hidden');

    resetDropzoneUI('dlFrontDropzone', 'dlFrontBadge', 'dlFrontStatusText', 'dlFrontSubtext', 'Front Side', 'DL Front Upload Area');
    resetDropzoneUI('dlBackDropzone', 'dlBackBadge', 'dlBackStatusText', 'dlBackSubtext', 'Back Side', 'DL Back Upload Area');
    resetDropzoneUI('rcFrontDropzone', 'rcFrontBadge', 'rcFrontStatusText', 'rcFrontSubtext', 'Front Side', 'RC Front Upload Area');
    resetDropzoneUI('rcBackDropzone', 'rcBackBadge', 'rcBackStatusText', 'rcBackSubtext', 'Back Side', 'RC Back Upload Area');
    
    const dlStatus = document.getElementById('dlUploadStatus');
    if (dlStatus) dlStatus.classList.add('hidden');
    const rcStatus = document.getElementById('rcUploadStatus');
    if (rcStatus) rcStatus.classList.add('hidden');
}

function resetDropzoneUI(dzId, badgeId, textId, subId, badgeText, defaultTitle) {
    const dz = document.getElementById(dzId);
    if (!dz) return;
    dz.classList.remove('uploaded');
    document.getElementById(badgeId).innerHTML = `<i class="fa-solid fa-circle"></i> ${badgeText}`;
    document.getElementById(textId).innerText = defaultTitle;
    document.getElementById(subId).innerText = 'Drag & drop or click browse';
}

function markDropzoneUploaded(dzId, badgeId, textId, subId, labelText, filename) {
    const dz = document.getElementById(dzId);
    if (!dz) return;
    dz.classList.add('uploaded');
    document.getElementById(badgeId).innerHTML = `<i class="fa-solid fa-circle-check"></i> ${labelText}`;
    document.getElementById(textId).innerText = "Uploaded!";
    document.getElementById(subId).innerText = filename;
}

/* DL Dual Upload Setup */
function setupDLDropzones() {
    const frontDz = document.getElementById('dlFrontDropzone');
    const frontInput = document.getElementById('dlFrontInput');
    const backDz = document.getElementById('dlBackDropzone');
    const backInput = document.getElementById('dlBackInput');

    if (!frontDz || !backDz) return;

    ['dragenter', 'dragover'].forEach(n => frontDz.addEventListener(n, (e) => { e.preventDefault(); frontDz.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach(n => frontDz.addEventListener(n, (e) => { e.preventDefault(); frontDz.classList.remove('dragover'); }));
    frontDz.addEventListener('drop', (e) => { if (e.dataTransfer.files.length > 0) handleDLFileSelect('front', e.dataTransfer.files[0]); });
    frontInput.addEventListener('change', (e) => { if (e.target.files.length > 0) handleDLFileSelect('front', e.target.files[0]); });

    ['dragenter', 'dragover'].forEach(n => backDz.addEventListener(n, (e) => { e.preventDefault(); backDz.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach(n => backDz.addEventListener(n, (e) => { e.preventDefault(); backDz.classList.remove('dragover'); }));
    backDz.addEventListener('drop', (e) => { if (e.dataTransfer.files.length > 0) handleDLFileSelect('back', e.dataTransfer.files[0]); });
    backInput.addEventListener('change', (e) => { if (e.target.files.length > 0) handleDLFileSelect('back', e.target.files[0]); });
}

function handleDLFileSelect(side, file) {
    if (!file.type.startsWith('image/')) {
        alert('Please upload a valid image file.');
        return;
    }

    if (side === 'front') {
        dlFrontFile = file;
        markDropzoneUploaded('dlFrontDropzone', 'dlFrontBadge', 'dlFrontStatusText', 'dlFrontSubtext', 'Front Side', file.name);
    } else {
        dlBackFile = file;
        markDropzoneUploaded('dlBackDropzone', 'dlBackBadge', 'dlBackStatusText', 'dlBackSubtext', 'Back Side', file.name);
    }

    checkAndTriggerDLOCR();
}

function checkAndTriggerDLOCR() {
    const statusBar = document.getElementById('dlUploadStatus');
    const statusMsg = document.getElementById('dlStatusMsg');
    const statusIcon = document.getElementById('dlStatusIcon');
    statusBar.classList.remove('hidden');

    if (dlFrontFile && !dlBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-clock"></i>';
        statusMsg.innerHTML = '<strong>Front Side Uploaded!</strong> Now please upload the <strong>Back Side</strong> image to start extraction.';
        return;
    }

    if (!dlFrontFile && dlBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-clock"></i>';
        statusMsg.innerHTML = '<strong>Back Side Uploaded!</strong> Now please upload the <strong>Front Side</strong> image to start extraction.';
        return;
    }

    if (dlFrontFile && dlBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-circle-check"></i>';
        statusMsg.innerHTML = '<strong>Both Front & Back Uploaded!</strong> Starting dual-image OCR extraction...';

        const formData = new FormData();
        formData.append('file_front', dlFrontFile);
        formData.append('file_back', dlBackFile);

        const frontReader = new FileReader();
        const backReader = new FileReader();

        frontReader.onload = (e1) => {
            backReader.onload = (e2) => {
                setupPreviewImages([
                    { label: "DL Front Side", url: e1.target.result },
                    { label: "DL Back Side", url: e2.target.result }
                ]);
            };
            backReader.readAsDataURL(dlBackFile);
        };
        frontReader.readAsDataURL(dlFrontFile);

        showLoader("Extracting fields from Front and Back Driving Licence images...");
        fetch('/api/ocr/dl', { method: 'POST', body: formData })
            .then(async res => {
                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || `Server error: ${res.status}`);
                }
                return res.json();
            })
            .then(data => renderResults(data))
            .catch(err => { alert('DL Processing Error: ' + err.message); hideLoader(); });
    }
}

/* RC Dual Upload Setup */
function setupRCDropzones() {
    const frontDz = document.getElementById('rcFrontDropzone');
    const frontInput = document.getElementById('rcFrontInput');
    const backDz = document.getElementById('rcBackDropzone');
    const backInput = document.getElementById('rcBackInput');

    if (!frontDz || !backDz) return;

    ['dragenter', 'dragover'].forEach(n => frontDz.addEventListener(n, (e) => { e.preventDefault(); frontDz.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach(n => frontDz.addEventListener(n, (e) => { e.preventDefault(); frontDz.classList.remove('dragover'); }));
    frontDz.addEventListener('drop', (e) => { if (e.dataTransfer.files.length > 0) handleRCFileSelect('front', e.dataTransfer.files[0]); });
    frontInput.addEventListener('change', (e) => { if (e.target.files.length > 0) handleRCFileSelect('front', e.target.files[0]); });

    ['dragenter', 'dragover'].forEach(n => backDz.addEventListener(n, (e) => { e.preventDefault(); backDz.classList.add('dragover'); }));
    ['dragleave', 'drop'].forEach(n => backDz.addEventListener(n, (e) => { e.preventDefault(); backDz.classList.remove('dragover'); }));
    backDz.addEventListener('drop', (e) => { if (e.dataTransfer.files.length > 0) handleRCFileSelect('back', e.dataTransfer.files[0]); });
    backInput.addEventListener('change', (e) => { if (e.target.files.length > 0) handleRCFileSelect('back', e.target.files[0]); });
}

function handleRCFileSelect(side, file) {
    if (!file.type.startsWith('image/')) {
        alert('Please upload an image file.');
        return;
    }

    if (side === 'front') {
        rcFrontFile = file;
        markDropzoneUploaded('rcFrontDropzone', 'rcFrontBadge', 'rcFrontStatusText', 'rcFrontSubtext', 'Front Side', file.name);
    } else {
        rcBackFile = file;
        markDropzoneUploaded('rcBackDropzone', 'rcBackBadge', 'rcBackStatusText', 'rcBackSubtext', 'Back Side', file.name);
    }

    checkAndTriggerRCOCR();
}

function checkAndTriggerRCOCR() {
    const statusBar = document.getElementById('rcUploadStatus');
    const statusMsg = document.getElementById('rcStatusMsg');
    const statusIcon = document.getElementById('rcStatusIcon');
    statusBar.classList.remove('hidden');

    if (rcFrontFile && !rcBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-clock"></i>';
        statusMsg.innerHTML = '<strong>Front Side Uploaded!</strong> Now please upload the <strong>Back Side</strong> image to start extraction.';
        return;
    }

    if (!rcFrontFile && rcBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-clock"></i>';
        statusMsg.innerHTML = '<strong>Back Side Uploaded!</strong> Now please upload the <strong>Front Side</strong> image to start extraction.';
        return;
    }

    if (rcFrontFile && rcBackFile) {
        statusIcon.innerHTML = '<i class="fa-solid fa-circle-check"></i>';
        statusMsg.innerHTML = '<strong>Both Front & Back Uploaded!</strong> Starting dual-image OCR extraction...';

        const formData = new FormData();
        formData.append('file_front', rcFrontFile);
        formData.append('file_back', rcBackFile);

        const frontReader = new FileReader();
        const backReader = new FileReader();

        frontReader.onload = (e1) => {
            backReader.onload = (e2) => {
                setupPreviewImages([
                    { label: "RC Front Side", url: e1.target.result },
                    { label: "RC Back Side", url: e2.target.result }
                ]);
            };
            backReader.readAsDataURL(rcBackFile);
        };
        frontReader.readAsDataURL(rcFrontFile);

        showLoader("Extracting data from Front and Back RC images...");
        fetch('/api/ocr/rc', { method: 'POST', body: formData })
            .then(async res => {
                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || `Server error: ${res.status}`);
                }
                return res.json();
            })
            .then(data => renderResults(data))
            .catch(err => { alert('RC Processing Error: ' + err.message); hideLoader(); });
    }
}

/* Sample Loaders */
function loadSampleDL(filenameFront, filenameBack) {
    switchDocMode('DL');

    markDropzoneUploaded('dlFrontDropzone', 'dlFrontBadge', 'dlFrontStatusText', 'dlFrontSubtext', 'Front Side', filenameFront);
    if (filenameBack) {
        markDropzoneUploaded('dlBackDropzone', 'dlBackBadge', 'dlBackStatusText', 'dlBackSubtext', 'Back Side', filenameBack);
    }

    const previewImgs = [{ label: "DL Front Side", url: `/uploads/${filenameFront}` }];
    if (filenameBack) {
        previewImgs.push({ label: "DL Back Side", url: `/uploads/${filenameBack}` });
    }
    setupPreviewImages(previewImgs);

    showLoader("Running PaddleOCR on Sample DL...");

    fetch('/api/ocr-sample-dl', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename_front: filenameFront, filename_back: filenameBack })
    })
    .then(res => res.json())
    .then(data => renderResults(data))
    .catch(err => { alert('Error processing sample DL: ' + err); hideLoader(); });
}

function loadSampleRC(filenameFront, filenameBack) {
    switchDocMode('RC');

    markDropzoneUploaded('rcFrontDropzone', 'rcFrontBadge', 'rcFrontStatusText', 'rcFrontSubtext', 'Front Side', filenameFront);
    markDropzoneUploaded('rcBackDropzone', 'rcBackBadge', 'rcBackStatusText', 'rcBackSubtext', 'Back Side', filenameBack);

    setupPreviewImages([
        { label: "RC Front Side", url: `/uploads/${filenameFront}` },
        { label: "RC Back Side", url: `/uploads/${filenameBack}` }
    ]);

    showLoader("Extracting combined fields from RC Front + Back...");

    fetch('/api/ocr-sample-rc', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename_front: filenameFront, filename_back: filenameBack })
    })
    .then(res => res.json())
    .then(data => renderResults(data))
    .catch(err => { alert('Error processing sample RC: ' + err); hideLoader(); });
}

/* Multi-Image Preview Management */
function setupPreviewImages(images) {
    const container = document.getElementById('previewContainer');
    const tabs = document.getElementById('previewTabs');
    container.classList.remove('hidden');

    tabs.innerHTML = '';
    currentActiveImageIndex = 0;

    images.forEach((img, idx) => {
        const btn = document.createElement('button');
        btn.className = `tab-btn ${idx === 0 ? 'active' : ''}`;
        btn.innerText = img.label;
        btn.onclick = () => switchPreviewTab(idx, images);
        tabs.appendChild(btn);
    });

    switchPreviewTab(0, images);
}

function switchPreviewTab(index, images) {
    currentActiveImageIndex = index;
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach((b, i) => b.classList.toggle('active', i === index));

    const imgPreview = document.getElementById('imagePreview');
    imgPreview.onload = () => {
        drawBoundingBoxes();
    };
    imgPreview.src = images[index].url;
}

function showLoader(msg) {
    document.getElementById('emptyState').classList.add('hidden');
    document.getElementById('resultsContent').classList.add('hidden');
    document.getElementById('loader').classList.remove('hidden');
    document.getElementById('resultsActions').classList.add('hidden');
    document.getElementById('loaderText').innerText = msg || "Processing OCR...";
}

function hideLoader() {
    document.getElementById('loader').classList.add('hidden');
}

function renderResults(data) {
    hideLoader();
    currentData = data;

    const resultsContent = document.getElementById('resultsContent');
    const resultsActions = document.getElementById('resultsActions');
    const docTypeBadge = document.getElementById('docTypeBadge');
    const cardsGrid = document.getElementById('cardsGrid');

    resultsContent.classList.remove('hidden');
    resultsActions.classList.remove('hidden');

    docTypeBadge.classList.remove('hidden');
    docTypeBadge.innerText = data.extracted_fields.document_type || "Document Extracted";

    cardsGrid.innerHTML = '';

    const fields = data.extracted_fields;

    const fieldConfig = {
        document_type: { label: "Doc Type", icon: "fa-file-lines" },
        dl_number: { label: "Driving Licence No", icon: "fa-id-card", highlight: true },
        registration_number: { label: "Registration No", icon: "fa-car", highlight: true },
        registration_date: { label: "Registration Date", icon: "fa-calendar-check" },
        reg_valid_till: { label: "Reg. Valid Till", icon: "fa-calendar-xmark" },
        name: { label: "Holder Name", icon: "fa-user" },
        owner_name: { label: "Owner Name", icon: "fa-user", highlight: true },
        father_husband_name: { label: "Father/Husband Name", icon: "fa-user-group" },
        dob: { label: "Date of Birth", icon: "fa-calendar-day" },
        blood_group: { label: "Blood Group", icon: "fa-droplet" },
        chassis_number: { label: "Chassis Number (VIN)", icon: "fa-gears", highlight: true },
        engine_number: { label: "Engine Number", icon: "fa-motorcycle" },
        fuel_type: { label: "Fuel Type", icon: "fa-gas-pump" },
        vehicle_class: { label: "Vehicle Class", icon: "fa-truck-pickup" },
        class_of_vehicle: { label: "Class of Vehicle (COV)", icon: "fa-truck-pickup", highlight: true },
        authorised_vehicles: { label: "Authorised Vehicle Classes", icon: "fa-truck-pickup", highlight: true },
        maker_name: { label: "Maker Name", icon: "fa-industry" },
        model_name: { label: "Model Name", icon: "fa-car-side" },
        mfg_month_year: { label: "Mfg Month & Year", icon: "fa-calendar" },
        colour: { label: "Vehicle Colour", icon: "fa-palette" },
        cubic_capacity: { label: "Cubic Capacity (CC)", icon: "fa-gauge-high" },
        body_type: { label: "Body Type", icon: "fa-car-rear" },
        seating_capacity: { label: "Seating Capacity", icon: "fa-chair" },
        financer_name: { label: "Financer Name", icon: "fa-building-columns" },
        tax_paid_upto: { label: "Tax Paid Upto", icon: "fa-file-invoice-dollar" },
        rto_office: { label: "RTO Office / Authority", icon: "fa-landmark" },
        issue_date: { label: "Issue Date", icon: "fa-calendar-check" },
        validity_nt: { label: "Validity (NT)", icon: "fa-shield-check" },
        validity_tr: { label: "Validity (TR)", icon: "fa-shield-halved" },
        address: { label: "Address", icon: "fa-location-dot", fullWidth: true }
    };

    for (const [key, val] of Object.entries(fields)) {
        if (key === 'document_type') continue;

        const config = fieldConfig[key] || { label: key.replace(/_/g, ' '), icon: 'fa-circle-info' };
        const displayVal = val || 'N/A';
        const isHighlight = config.highlight ? 'highlight' : '';
        const isFullWidth = config.fullWidth ? 'full-width' : '';

        const cardHTML = `
            <div class="field-card ${isFullWidth}">
                <span class="field-label">
                    <span><i class="fa-solid ${config.icon}"></i> ${config.label}</span>
                </span>
                <span class="field-value ${isHighlight}">${displayVal}</span>
            </div>
        `;
        cardsGrid.innerHTML += cardHTML;
    }

    // Populate Raw Text Accordion
    const rawList = document.getElementById('rawList');
    document.getElementById('rawCount').innerText = data.ocr_lines.length;
    rawList.innerHTML = '';

    data.ocr_lines.forEach(item => {
        const confPercent = (item.confidence * 100).toFixed(1);
        const sourceTag = item.source ? `<span class="source-badge">${item.source}</span>` : '';
        rawList.innerHTML += `
            <li class="raw-item">
                <span>${sourceTag}${item.text}</span>
                <span class="conf-pill">${confPercent}%</span>
            </li>
        `;
    });

    drawBoundingBoxes();
}

function drawBoundingBoxes() {
    const canvas = document.getElementById('bboxCanvas');
    const img = document.getElementById('imagePreview');
    const toggleBoxes = document.getElementById('toggleBoxes');

    if (!img || !currentData || !currentData.ocr_lines) return;

    const ctx = canvas.getContext('2d');

    if (!toggleBoxes.checked) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        return;
    }

    canvas.width = img.clientWidth;
    canvas.height = img.clientHeight;

    const scaleX = img.clientWidth / img.naturalWidth;
    const scaleY = img.clientHeight / img.naturalHeight;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = '#10b981';
    ctx.lineWidth = 2;
    ctx.fillStyle = 'rgba(16, 185, 129, 0.15)';

    const currentSourceFilter = currentActiveImageIndex === 0 ? 'front' : 'back';

    currentData.ocr_lines.forEach(item => {
        if (currentSourceFilter && item.source && item.source !== currentSourceFilter) return;

        const box = item.box;
        if (!box || box.length < 4) return;

        ctx.beginPath();
        ctx.moveTo(box[0][0] * scaleX, box[0][1] * scaleY);
        ctx.lineTo(box[1][0] * scaleX, box[1][1] * scaleY);
        ctx.lineTo(box[2][0] * scaleX, box[2][1] * scaleY);
        ctx.lineTo(box[3][0] * scaleX, box[3][1] * scaleY);
        ctx.closePath();
        ctx.stroke();
        ctx.fill();
    });
}

function toggleBoundingBoxes() {
    drawBoundingBoxes();
}

function toggleRawText() {
    const body = document.getElementById('rawTextBody');
    const chevron = document.getElementById('rawChevron');
    body.classList.toggle('hidden');
    chevron.classList.toggle('fa-chevron-up');
    chevron.classList.toggle('fa-chevron-down');
}

function copyJSON() {
    if (!currentData) return;
    navigator.clipboard.writeText(JSON.stringify(currentData.extracted_fields, null, 2))
        .then(() => alert('Extracted fields copied to clipboard!'))
        .catch(err => alert('Failed to copy: ' + err));
}
