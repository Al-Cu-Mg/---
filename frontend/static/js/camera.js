/** Camera handling logic — делегирование на document */
(function () {
    'use strict';

    var API_BASE = window.location.origin || 'http://localhost:8000';
    var WS_BASE = (window.location.protocol === 'https:' ? 'wss:' : 'ws:') + '//' + window.location.host;

    var stream = null;
    var video = null;
    var canvas = null;
    var ctx = null;
    var isProcessing = false;
    var ws = null;

    function getEl(id) {
        return document.getElementById(id);
    }

    function getCameraElements() {
        video = getEl('camera-video');
        canvas = getEl('camera-canvas');
        if (canvas) ctx = canvas.getContext('2d');
        return !!(video && canvas && ctx);
    }

    function getStartBtn() { return getEl('start-camera'); }
    function getStopBtn() { return getEl('stop-camera'); }
    function getSegmentationCheckbox() { return getEl('camera-segmentation'); }

    function startCamera(ev) {
        if (ev) ev.preventDefault();
        if (!getCameraElements()) {
            alert('Ошибка: элементы камеры не найдены. Обновите страницу (F5).');
            return;
        }
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            alert('Браузер не поддерживает камеру. Откройте сайт в Chrome или Firefox.');
            return;
        }

        var btn = getStartBtn();
        if (btn) {
            btn.disabled = true;
            btn.textContent = 'Подключение...';
        }

        navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: { ideal: 'user' }
            }
        }).then(function (mediaStream) {
            stream = mediaStream;
            video.srcObject = stream;
            video.style.display = 'block';
            return video.play();
        }).then(function () {
            if (btn) {
                btn.style.display = 'none';
                btn.disabled = false;
                btn.textContent = 'Запустить камеру';
            }
            var stopBtn = getStopBtn();
            if (stopBtn) stopBtn.style.display = 'inline-block';
            return new Promise(function (resolve) {
                if (video.videoWidth > 0) { resolve(); return; }
                video.onloadedmetadata = resolve;
                setTimeout(resolve, 800);
            });
        }).then(function () {
            processCameraFrames();
        }).catch(function (err) {
            console.error('Camera error:', err);
            if (btn) {
                btn.disabled = false;
                btn.textContent = 'Запустить камеру';
            }
            alert('Не удалось включить камеру.\n\n' +
                '1) Разрешите доступ к камере для этого сайта (иконка замка/камеры в адресной строке).\n' +
                '2) Убедитесь, что камера не занята другим приложением.\n' +
                '3) Откройте страницу по адресу http://localhost:8000 (не 127.0.0.1 или другим).');
        });
    }

    function stopCamera(ev) {
        if (ev) ev.preventDefault();
        getCameraElements();
        if (stream) {
            stream.getTracks().forEach(function (t) { t.stop(); });
            stream = null;
        }
        if (ws) {
            ws.close();
            ws = null;
        }
        if (video) video.style.display = 'none';
        if (ctx && canvas) ctx.clearRect(0, 0, canvas.width, canvas.height);
        var sb = getStartBtn();
        if (sb) {
            sb.style.display = 'inline-block';
            sb.disabled = false;
            sb.textContent = 'Запустить камеру';
        }
        var stopBtn = getStopBtn();
        if (stopBtn) stopBtn.style.display = 'none';
        isProcessing = false;
    }

    function processCameraFrames() {
        if (!stream || !video || !canvas || !ctx || isProcessing) return;
        isProcessing = true;
        canvas.width = video.videoWidth || 640;
        canvas.height = video.videoHeight || 480;

        try {
            ws = new WebSocket(WS_BASE + '/ws/camera');
            ws.onopen = function () {
                captureAndSendFrame();
            };
            ws.onmessage = function (event) {
                try {
                    var result = JSON.parse(event.data);
                    displayCameraResults(result);
                } catch (e) {}
                if (isProcessing) setTimeout(captureAndSendFrame, 150);
            };
            ws.onerror = function () {
                fallbackProcessFrames();
            };
            ws.onclose = function () { ws = null; };
        } catch (err) {
            fallbackProcessFrames();
        }
    }

    function captureAndSendFrame() {
        getCameraElements();
        if (!stream || !ws || ws.readyState !== 1 || !video || !canvas || !ctx) return;
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        var imageData = canvas.toDataURL('image/jpeg', 0.8);
        var seg = getSegmentationCheckbox();
        ws.send(JSON.stringify({
            image: imageData,
            enable_segmentation: seg ? seg.checked : false
        }));
    }

    function fallbackProcessFrames() {
        getCameraElements();
        if (!stream || !video || !canvas || !ctx) return;
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        var imageData = canvas.toDataURL('image/jpeg', 0.8);
        var seg = getSegmentationCheckbox();
        fetch(API_BASE + '/api/process/camera', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image: imageData,
                enable_segmentation: seg ? seg.checked : false,
                save: false
            })
        }).then(function (r) {
            return r.ok ? r.json() : null;
        }).then(function (data) {
            if (data) displayCameraResults(data);
        }).catch(function () {});
        if (isProcessing && stream) setTimeout(fallbackProcessFrames, 300);
    }

    function displayCameraResults(result) {
        var sc = getEl('camera-ship-count');
        var cf = getEl('camera-confidence');
        if (sc) sc.textContent = result.ship_count != null ? result.ship_count : 0;
        if (cf) cf.textContent = ((result.avg_confidence || 0) * 100).toFixed(1) + '%';
        getCameraElements();
        if (!ctx || !canvas || !video) return;
        if (result.annotated_frame) {
            var img = new Image();
            img.onload = function () {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            };
            img.src = 'data:image/jpeg;base64,' + result.annotated_frame;
        } else {
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            if (result.detections && result.detections.length > 0) {
                result.detections.forEach(function (d) {
                    var b = d.bbox || {};
                    ctx.strokeStyle = '#00ff00';
                    ctx.lineWidth = 3;
                    ctx.strokeRect(b.x1 || 0, b.y1 || 0, b.width || 0, b.height || 0);
                    ctx.fillStyle = '#00ff00';
                    ctx.font = '16px Arial';
                    var label = (d.class_name || '') + ': ' + ((d.confidence || 0) * 100).toFixed(1) + '%';
                    ctx.fillRect(b.x1 || 0, (b.y1 || 0) - 25, ctx.measureText(label).width + 10, 25);
                    ctx.fillStyle = '#000';
                    ctx.fillText(label, (b.x1 || 0) + 5, (b.y1 || 0) - 8);
                });
            }
        }
    }

    function onDocumentClick(ev) {
        var id = ev && ev.target && ev.target.id;
        if (id === 'start-camera') {
            startCamera(ev);
        } else if (id === 'stop-camera') {
            stopCamera(ev);
        }
    }

    document.addEventListener('click', onDocumentClick, false);

    window.debugCamera = function () {
        var ok = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
        console.log('Камера: getUserMedia доступен =', ok, '; origin =', window.location.origin);
        console.log('Элементы: start-camera =', !!getEl('start-camera'), ', camera-canvas =', !!getEl('camera-canvas'));
        if (ok) startCamera();
    };
})();
