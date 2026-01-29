/** Main application logic */
const API_BASE = window.location.origin || 'http://localhost:8000';

// Tab switching
document.querySelectorAll('.tab-button').forEach(button => {
    button.addEventListener('click', () => {
        const tabName = button.dataset.tab;
        
        // Update buttons
        document.querySelectorAll('.tab-button').forEach(b => b.classList.remove('active'));
        button.classList.add('active');
        
        // Update content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(`${tabName}-tab`).classList.add('active');
        
        // Load data for specific tabs
        if (tabName === 'history') {
            loadHistory();
        } else if (tabName === 'stats') {
            loadStats();
        }
    });
});

// File upload handlers
const imageUpload = document.getElementById('image-upload');
const videoUpload = document.getElementById('video-upload');
const filePreview = document.getElementById('file-preview');
const previewContent = document.getElementById('preview-content');
const processButton = document.getElementById('process-button');
const processingStatus = document.getElementById('processing-status');
const frameSkipLabel = document.getElementById('frame-skip-label');

let currentFile = null;
let currentFileType = null;

imageUpload.addEventListener('change', (e) => {
    handleFileSelect(e.target.files[0], 'image');
});

videoUpload.addEventListener('change', (e) => {
    handleFileSelect(e.target.files[0], 'video');
});

function handleFileSelect(file, type) {
    if (!file) return;
    
    currentFile = file;
    currentFileType = type;
    
    // Show preview
    previewContent.innerHTML = '';
    
    if (type === 'image') {
        const img = document.createElement('img');
        img.src = URL.createObjectURL(file);
        img.style.maxWidth = '100%';
        previewContent.appendChild(img);
        frameSkipLabel.style.display = 'none';
    } else {
        const video = document.createElement('video');
        video.src = URL.createObjectURL(file);
        video.controls = true;
        video.style.maxWidth = '100%';
        previewContent.appendChild(video);
        frameSkipLabel.style.display = 'flex';
    }
    
    filePreview.style.display = 'block';
    document.getElementById('results-section').style.display = 'none';
}

// Process button
processButton.addEventListener('click', async () => {
    if (!currentFile) return;
    
    const enableSegmentation = document.getElementById('enable-segmentation').checked;
    const formData = new FormData();
    formData.append('file', currentFile);
    
    processingStatus.style.display = 'block';
    processingStatus.className = 'status-message processing';
    processingStatus.textContent = 'Обработка...';
    processButton.disabled = true;
    
    try {
        let endpoint = currentFileType === 'image' ? '/api/upload/image' : '/api/upload/video';
        const params = new URLSearchParams({
            enable_segmentation: enableSegmentation
        });
        
        if (currentFileType === 'video') {
            const frameSkip = document.getElementById('frame-skip').value;
            params.append('frame_skip', frameSkip);
        }
        
        const response = await fetch(`${API_BASE}${endpoint}?${params}`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Ошибка: ${response.statusText}`);
        }
        
        const result = await response.json();
        
        // Display results
        displayResults(result, currentFileType);
        
        processingStatus.className = 'status-message success';
        processingStatus.textContent = 'Обработка завершена успешно!';
        
    } catch (error) {
        processingStatus.className = 'status-message error';
        processingStatus.textContent = `Ошибка: ${error.message}`;
    } finally {
        processButton.disabled = false;
    }
});

// Display results
function displayResults(result, type) {
    const resultsSection = document.getElementById('results-section');
    resultsSection.style.display = 'block';
    
    // Update stats
    document.getElementById('ship-count').textContent = result.ship_count || 0;
    document.getElementById('avg-confidence').textContent = 
        `${((result.avg_confidence || 0) * 100).toFixed(1)}%`;
    
    // Update detections table
    const tableBody = document.querySelector('#detections-table tbody');
    tableBody.innerHTML = '';
    
    if (result.detections && result.detections.length > 0) {
        result.detections.forEach((detection, index) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${index + 1}</td>
                <td>${detection.class_name}</td>
                <td>${(detection.confidence * 100).toFixed(1)}%</td>
                <td>(${detection.bbox.x1.toFixed(0)}, ${detection.bbox.y1.toFixed(0)}) - (${detection.bbox.x2.toFixed(0)}, ${detection.bbox.y2.toFixed(0)})</td>
            `;
            tableBody.appendChild(row);
        });
    }
    
    // For images, we need to load the annotated image
    if (type === 'image') {
        // In a real implementation, you would fetch the annotated image from the server
        // For now, we'll draw bounding boxes on the canvas
        drawDetectionsOnCanvas(result);
    }
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

// Draw detections on canvas
function drawDetectionsOnCanvas(result) {
    const canvas = document.getElementById('result-canvas');
    const ctx = canvas.getContext('2d');
    
    // Load original image
    const img = new Image();
    img.onload = () => {
        canvas.width = img.width;
        canvas.height = img.height;
        ctx.drawImage(img, 0, 0);
        
        // Draw bounding boxes
        if (result.detections) {
            result.detections.forEach(detection => {
                const bbox = detection.bbox;
                ctx.strokeStyle = '#00ff00';
                ctx.lineWidth = 3;
                ctx.strokeRect(bbox.x1, bbox.y1, bbox.width, bbox.height);
                
                // Draw label
                ctx.fillStyle = '#00ff00';
                ctx.font = '16px Arial';
                ctx.fillText(
                    `${detection.class_name}: ${(detection.confidence * 100).toFixed(1)}%`,
                    bbox.x1,
                    bbox.y1 - 5
                );
            });
        }
    };
    
    // Get image from preview
    const previewImg = previewContent.querySelector('img');
    if (previewImg) {
        img.src = previewImg.src;
    }
}

// Load history
async function loadHistory() {
    const filter = document.getElementById('history-filter').value;
    const params = filter ? `?request_type=${filter}` : '';
    
    try {
        const response = await fetch(`${API_BASE}/api/history${params}`);
        const history = await response.json();
        
        const historyList = document.getElementById('history-list');
        historyList.innerHTML = '';
        
        if (history.length === 0) {
            historyList.innerHTML = '<p style="text-align: center; color: #666; padding: 40px;">История пуста</p>';
            return;
        }
        
        history.forEach(item => {
            const historyItem = document.createElement('div');
            historyItem.className = 'history-item';
            historyItem.innerHTML = `
                <div class="history-item-header">
                    <span class="history-item-type">${getTypeLabel(item.request_type)}</span>
                    <span class="history-item-date">${formatDate(item.timestamp)}</span>
                </div>
                ${item.filename ? `<div style="margin-bottom: 10px; font-weight: 500;">${item.filename}</div>` : ''}
                <div class="history-item-stats">
                    <div class="history-stat">Судов: <strong>${item.total_ships}</strong></div>
                    <div class="history-stat">Уверенность: <strong>${(item.avg_confidence * 100).toFixed(1)}%</strong></div>
                    <div class="history-stat">Статус: <strong>${item.status}</strong></div>
                </div>
            `;
            historyList.appendChild(historyItem);
        });
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

// Load stats
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const stats = await response.json();
        
        document.getElementById('total-requests').textContent = stats.total_requests;
        document.getElementById('total-ships').textContent = stats.total_ships_detected;
        document.getElementById('overall-confidence').textContent = 
            `${(stats.avg_confidence * 100).toFixed(1)}%`;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Report generation
document.getElementById('generate-pdf').addEventListener('click', async () => {
    try {
        const response = await fetch(`${API_BASE}/api/report/pdf`);
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'ship_monitoring_report.pdf';
        a.click();
    } catch (error) {
        alert(`Ошибка генерации PDF: ${error.message}`);
    }
});

document.getElementById('generate-excel').addEventListener('click', async () => {
    try {
        const response = await fetch(`${API_BASE}/api/report/excel`);
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'ship_monitoring_report.xlsx';
        a.click();
    } catch (error) {
        alert(`Ошибка генерации Excel: ${error.message}`);
    }
});

// Refresh history button
document.getElementById('refresh-history').addEventListener('click', loadHistory);
document.getElementById('history-filter').addEventListener('change', loadHistory);

// Stream by URL
const streamUrlInput = document.getElementById('stream-url');
const streamDurationInput = document.getElementById('stream-duration');
const streamFrameSkipInput = document.getElementById('stream-frame-skip');
const streamSegmentationCheckbox = document.getElementById('stream-segmentation');
const streamProcessBtn = document.getElementById('stream-process-btn');
const streamStatusEl = document.getElementById('stream-status');
const streamResultsEl = document.getElementById('stream-results');

if (streamProcessBtn) {
    streamProcessBtn.addEventListener('click', processStreamByUrl);
}

async function processStreamByUrl() {
    const url = (streamUrlInput && streamUrlInput.value) ? streamUrlInput.value.trim() : '';
    if (!url) {
        alert('Введите ссылку на видео или стрим (YouTube, Rutube и т.д.).');
        return;
    }
    const duration = streamDurationInput ? parseInt(streamDurationInput.value, 10) : 60;
    const frameSkip = streamFrameSkipInput ? parseInt(streamFrameSkipInput.value, 10) : 5;
    const enableSegmentation = streamSegmentationCheckbox ? streamSegmentationCheckbox.checked : false;

    if (streamStatusEl) {
        streamStatusEl.style.display = 'block';
        streamStatusEl.className = 'status-message processing';
        streamStatusEl.textContent = 'Получение потока и обработка кадров... Это может занять несколько минут.';
    }
    if (streamProcessBtn) {
        streamProcessBtn.disabled = true;
    }
    if (streamResultsEl) streamResultsEl.style.display = 'none';

    try {
        const response = await fetch(API_BASE + '/api/process/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                url: url,
                duration_seconds: duration,
                frame_skip: frameSkip,
                enable_segmentation: enableSegmentation
            })
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({ detail: response.statusText }));
            throw new Error(err.detail || response.statusText);
        }

        const result = await response.json();

        if (streamStatusEl) {
            streamStatusEl.className = 'status-message success';
            streamStatusEl.textContent = 'Обработка завершена.';
        }

        displayStreamResults(result);
        if (streamResultsEl) streamResultsEl.style.display = 'block';
    } catch (err) {
        if (streamStatusEl) {
            streamStatusEl.className = 'status-message error';
            streamStatusEl.textContent = 'Ошибка: ' + (err.message || 'не удалось обработать стрим');
        }
    } finally {
        if (streamProcessBtn) streamProcessBtn.disabled = false;
    }
}

function displayStreamResults(result) {
    const totalShipsEl = document.getElementById('stream-total-ships');
    const avgConfEl = document.getElementById('stream-avg-conf');
    const framesEl = document.getElementById('stream-frames');
    const lastFrameImg = document.getElementById('stream-last-frame');
    const tableBody = document.querySelector('#stream-detections-table tbody');
    const galleryEl = document.getElementById('stream-highlights-gallery');

    if (result.statistics) {
        if (totalShipsEl) totalShipsEl.textContent = result.statistics.total_ships_detected || 0;
        if (avgConfEl) avgConfEl.textContent = ((result.statistics.avg_confidence || 0) * 100).toFixed(1) + '%';
    }
    if (result.video_info && result.video_info.processed_frames != null) {
        if (framesEl) framesEl.textContent = result.video_info.processed_frames;
    }

    if (result.last_annotated_frame && lastFrameImg) {
        lastFrameImg.src = 'data:image/jpeg;base64,' + result.last_annotated_frame;
        lastFrameImg.style.display = 'block';
    } else if (lastFrameImg) {
        lastFrameImg.style.display = 'none';
    }

    if (galleryEl) {
        galleryEl.innerHTML = '';
        const highlights = result.frame_highlights || [];
        highlights.forEach(function (h) {
            const card = document.createElement('div');
            card.className = 'stream-highlight-card';
            const img = document.createElement('img');
            img.alt = 'Кадр ' + h.frame_number;
            img.src = h.image_base64 ? ('data:image/jpeg;base64,' + h.image_base64) : '';
            const info = document.createElement('div');
            info.className = 'stream-highlight-info';
            info.innerHTML = '<strong>Кадр ' + h.frame_number + '</strong>' +
                '<span>Время: ' + (h.time_formatted || h.timestamp_sec) + '</span>' +
                '<span>Судов: ' + (h.ship_count || 0) + '</span>';
            card.appendChild(img);
            card.appendChild(info);
            galleryEl.appendChild(card);
        });
    }

    if (tableBody) {
        tableBody.innerHTML = '';
        const detections = result.last_detections || [];
        detections.forEach((d, i) => {
            const row = document.createElement('tr');
            const bbox = d.bbox || {};
            row.innerHTML = '<td>' + (i + 1) + '</td><td>' + (d.class_name || '') + '</td><td>' +
                ((d.confidence || 0) * 100).toFixed(1) + '%</td><td>' +
                '(' + (bbox.x1 || 0).toFixed(0) + ',' + (bbox.y1 || 0).toFixed(0) + ') - (' +
                (bbox.x2 || 0).toFixed(0) + ',' + (bbox.y2 || 0).toFixed(0) + ')</td>';
            tableBody.appendChild(row);
        });
    }
}

// Helper functions
function getTypeLabel(type) {
    const labels = {
        'image': '📷 Изображение',
        'video': '🎥 Видео',
        'camera': '📹 Камера',
        'stream': '🔗 Стрим по ссылке'
    };
    return labels[type] || type;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}
