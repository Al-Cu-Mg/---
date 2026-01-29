/** Visualization utilities */
function drawBoundingBoxes(canvas, detections, image) {
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    canvas.width = image.width;
    canvas.height = image.height;
    
    // Draw image
    ctx.drawImage(image, 0, 0);
    
    // Draw bounding boxes
    detections.forEach((detection, index) => {
        const bbox = detection.bbox;
        const colors = ['#00ff00', '#ff0000', '#0000ff', '#ffff00', '#ff00ff', '#00ffff'];
        const color = colors[index % colors.length];
        
        // Draw bounding box
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.strokeRect(bbox.x1, bbox.y1, bbox.width, bbox.height);
        
        // Draw label background
        ctx.fillStyle = color;
        ctx.font = 'bold 16px Arial';
        const label = `${detection.class_name}: ${(detection.confidence * 100).toFixed(1)}%`;
        const textMetrics = ctx.measureText(label);
        const labelHeight = 20;
        const labelWidth = textMetrics.width + 10;
        
        ctx.fillRect(bbox.x1, bbox.y1 - labelHeight, labelWidth, labelHeight);
        
        // Draw label text
        ctx.fillStyle = '#000';
        ctx.fillText(label, bbox.x1 + 5, bbox.y1 - 5);
    });
}

function drawSegmentationMasks(canvas, detections, image) {
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    canvas.width = image.width;
    canvas.height = image.height;
    
    // Draw image
    ctx.drawImage(image, 0, 0);
    
    // Draw masks
    detections.forEach((detection, index) => {
        if (!detection.mask) return;
        
        const colors = [
            [0, 255, 0, 0.5],    // Green
            [255, 0, 0, 0.5],    // Red
            [0, 0, 255, 0.5],    // Blue
            [255, 255, 0, 0.5],  // Yellow
            [255, 0, 255, 0.5],  // Magenta
            [0, 255, 255, 0.5],  // Cyan
        ];
        const color = colors[index % colors.length];
        
        // Convert mask to ImageData
        const mask = detection.mask;
        const maskData = ctx.createImageData(canvas.width, canvas.height);
        
        for (let y = 0; y < canvas.height; y++) {
            for (let x = 0; x < canvas.width; x++) {
                const maskY = Math.floor((y / canvas.height) * mask.length);
                const maskX = Math.floor((x / canvas.width) * mask[0].length);
                const maskValue = mask[maskY] && mask[maskY][maskX] ? 1 : 0;
                
                const idx = (y * canvas.width + x) * 4;
                if (maskValue > 0.5) {
                    maskData.data[idx] = color[0];     // R
                    maskData.data[idx + 1] = color[1]; // G
                    maskData.data[idx + 2] = color[2]; // B
                    maskData.data[idx + 3] = color[3] * 255; // A
                }
            }
        }
        
        ctx.putImageData(maskData, 0, 0);
        
        // Draw bounding box
        const bbox = detection.bbox;
        ctx.strokeStyle = `rgb(${color[0]}, ${color[1]}, ${color[2]})`;
        ctx.lineWidth = 2;
        ctx.strokeRect(bbox.x1, bbox.y1, bbox.width, bbox.height);
        
        // Draw label
        ctx.fillStyle = `rgb(${color[0]}, ${color[1]}, ${color[2]})`;
        ctx.font = 'bold 16px Arial';
        const label = `${detection.class_name}: ${(detection.confidence * 100).toFixed(1)}%`;
        const textMetrics = ctx.measureText(label);
        const labelHeight = 20;
        const labelWidth = textMetrics.width + 10;
        
        ctx.fillRect(bbox.x1, bbox.y1 - labelHeight, labelWidth, labelHeight);
        ctx.fillStyle = '#000';
        ctx.fillText(label, bbox.x1 + 5, bbox.y1 - 5);
    });
}

function createStatsChart(data) {
    // Simple bar chart using canvas
    const canvas = document.createElement('canvas');
    canvas.width = 400;
    canvas.height = 200;
    const ctx = canvas.getContext('2d');
    
    const maxValue = Math.max(...data.values);
    const barWidth = canvas.width / data.labels.length;
    const maxBarHeight = canvas.height - 40;
    
    // Draw bars
    data.labels.forEach((label, index) => {
        const value = data.values[index];
        const barHeight = (value / maxValue) * maxBarHeight;
        const x = index * barWidth + 10;
        const y = canvas.height - barHeight - 20;
        
        ctx.fillStyle = '#1a5490';
        ctx.fillRect(x, y, barWidth - 20, barHeight);
        
        ctx.fillStyle = '#333';
        ctx.font = '12px Arial';
        ctx.fillText(label, x, canvas.height - 5);
        ctx.fillText(value.toString(), x + barWidth / 2 - 10, y - 5);
    });
    
    return canvas;
}
