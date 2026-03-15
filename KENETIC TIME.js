<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>kinetic · automatic clock</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: #0b0e14;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            font-family: 'Segoe UI', Roboto, system-ui, sans-serif;
        }

        .card {
            background: rgba(22, 28, 40, 0.8);
            backdrop-filter: blur(4px);
            border-radius: 3rem 3rem 2rem 2rem;
            padding: 2rem 2.5rem 2.2rem 2.5rem;
            box-shadow: 0 25px 40px -10px rgba(0, 0, 0, 0.7), inset 0 0 0 1px rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 220, 150, 0.15);
        }

        canvas {
            display: block;
            width: 340px;
            height: 340px;
            border-radius: 50%;
            box-shadow: 0 0 30px #2f3b4e66, 0 20px 30px -5px #00000080, inset 0 -3px 8px rgba(0,0,0,0.6), inset 0 3px 8px rgba(255,215,140,0.1);
            transition: box-shadow 0.2s ease;
            background: #1a212e; /* deep matte background */
        }

        canvas:hover {
            box-shadow: 0 0 38px #b47c5e55, 0 20px 30px -3px #000, inset 0 -2px 5px #543e2e, inset 0 2px 12px #ffdfa07f;
        }

        .info {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-top: 1.2rem;
            color: #d9cfb5;
            padding: 0 0.5rem;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            font-weight: 400;
            font-size: 0.9rem;
            text-shadow: 0 2px 4px black;
        }

        .info span {
            color: #f3dbb6;
            background: #2d384b;
            padding: 0.4rem 1rem;
            border-radius: 40px;
            font-size: 0.85rem;
            font-weight: 500;
            border: 1px solid #5e6b7e40;
            backdrop-filter: blur(4px);
            box-shadow: inset 0 1px 3px #ffffff0d, 0 4px 6px #00000040;
        }

        .info .label {
            background: transparent;
            border: none;
            box-shadow: none;
            padding: 0;
            color: #b9af9a;
            font-weight: 300;
        }

        .footnote {
            text-align: center;
            margin-top: 0.6rem;
            color: #7d8aa0;
            font-size: 0.7rem;
            letter-spacing: 2px;
            font-weight: 300;
        }
    </style>
</head>
<body>
<div class="card">
    <!-- kinetic canvas: width & height double for sharp retina, but css keeps it clean -->
    <canvas id="clockCanvas" width="600" height="600"></canvas>

    <div class="info">
        <span class="label">⚡ kinetic</span>
        <span id="digitalPreview">00:00:00</span>
    </div>
    <div class="footnote">automatic · second wind</div>
</div>

<script>
    (function() {
        const canvas = document.getElementById('clockCanvas');
        const ctx = canvas.getContext('2d');

        // digital time indicator
        const digitalSpan = document.getElementById('digitalPreview');

        // desired size for sharp rendering (600x600 logical, but display size will be 340x340 via css)
        const size = 600;            // canvas logical resolution
        const centerX = size / 2;
        const centerY = size / 2;

        // fixed base radius – all scales proportionally
        const baseRadius = 240;       // leaves comfortable margin

        // --------------------------------------------------------------
        // elegant kinetic style: sharp metallic + thin floating lines
        // --------------------------------------------------------------

        function drawClock() {
            const now = new Date();
            const hours = now.getHours() % 12;          // 0–11
            const minutes = now.getMinutes();            // 0–59
            const seconds = now.getSeconds();            // 0–59
            const millis = now.getMilliseconds();        // for smooth continuous seconds motion

            // precise continuous angles (radians, zero = top, clockwise)
            const secondAngle = (seconds + millis / 1000) * (Math.PI * 2 / 60) - Math.PI / 2;
            const minuteAngle = (minutes + seconds / 60) * (Math.PI * 2 / 60) - Math.PI / 2;
            // hour moves continuously with minutes (and indirectly with seconds, but minute precision is enough)
            const hourAngle = (hours + minutes / 60) * (Math.PI * 2 / 12) - Math.PI / 2;

            // update digital display (hh:mm:ss, 24h format)
            const pad = (n) => n.toString().padStart(2, '0');
            digitalSpan.innerText = `${pad(now.getHours())}:${pad(minutes)}:${pad(seconds)}`;

            // ---------- clear background with deep radial gradient ----------
            const grad = ctx.createRadialGradient(centerX-40, centerY-30, 60, centerX, centerY, 450);
            grad.addColorStop(0, '#212b3c');
            grad.addColorStop(0.5, '#17212b');
            grad.addColorStop(1, '#0f141e');
            ctx.fillStyle = grad;
            ctx.fillRect(0, 0, size, size);

            // soft outer glow (air)
            ctx.shadowColor = '#ffe5b0';
            ctx.shadowBlur = 22;
            ctx.shadowOffsetX = 0;
            ctx.shadowOffsetY = 2;
            ctx.beginPath();
            ctx.arc(centerX, centerY, baseRadius + 9, 0, 2 * Math.PI);
            ctx.strokeStyle = '#b7a88b20';
            ctx.lineWidth = 3.5;
            ctx.stroke();
            ctx.shadowBlur = 0;   // reset for fine elements

            // ---------- main metallic ring ----------
            ctx.shadowColor = '#ffeac2';
            ctx.shadowBlur = 16;
            ctx.shadowOffsetX = 0;
            ctx.shadowOffsetY = 1;
            ctx.beginPath();
            ctx.arc(centerX, centerY, baseRadius, 0, 2 * Math.PI);
            ctx.strokeStyle = '#efdbbe';
            ctx.lineWidth = 5.5;
            ctx.stroke();

            // inner thin ring (kinetic detail)
            ctx.shadowBlur = 10;
            ctx.shadowColor = '#dabf8f';
            ctx.beginPath();
            ctx.arc(centerX, centerY, baseRadius - 16, 0, 2 * Math.PI);
            ctx.strokeStyle = '#faeaca';
            ctx.lineWidth = 1.8;
            ctx.stroke();

            // subtle index ring (dotted like fine engineering)
            ctx.shadowBlur = 6;
            ctx.beginPath();
            ctx.arc(centerX, centerY, baseRadius - 38, 0, 2 * Math.PI);
            ctx.strokeStyle = '#8e9eb350';
            ctx.lineWidth = 1.2;
            ctx.stroke();

            // ---------- minute ticks (60 dashes) + cardinal dots ----------
            ctx.shadowBlur = 7;
            ctx.shadowColor = '#b8a477';
            ctx.lineWidth = 2.2;
            ctx.strokeStyle = '#eddbbd';
            ctx.beginPath();

            for (let i = 0; i < 60; i++) {
                const rad = i * (Math.PI * 2 / 60) - Math.PI / 2; // start at top
                const innerR = baseRadius - 28;
                const outerR = baseRadius - 8;
                const x1 = centerX + Math.cos(rad) * innerR;
                const y1 = centerY + Math.sin(rad) * innerR;
                const x2 = centerX + Math.cos(rad) * outerR;
                const y2 = centerY + Math.sin(rad) * outerR;

                // every 5th tick is longer & bolder
                if (i % 5 === 0) {
                    ctx.lineWidth = 3.5;
                    ctx.strokeStyle = '#f5e9d4';
                    // longer: from innerR-10 to outerR+4
                    const longInner = centerX + Math.cos(rad) * (baseRadius - 42);
                    const longOuter = centerX + Math.cos(rad) * (baseRadius - 2);
                    ctx.beginPath();
                    ctx.moveTo(longInner, centerY + Math.sin(rad) * (baseRadius - 42));
                    ctx.lineTo(longOuter, centerY + Math.sin(rad) * (baseRadius - 2));
                    ctx.stroke();
                } else {
                    ctx.lineWidth = 1.6;
                    ctx.strokeStyle = '#c2b49b';
                    ctx.beginPath();
                    ctx.moveTo(x1, y1);
                    ctx.lineTo(x2, y2);
                    ctx.stroke();
                }
            }

            // ---------- small floating orbs at quarters (kinetic accent) ----------
            ctx.shadowBlur = 12;
            ctx.shadowColor = '#fed896';
            for (let q = 0; q < 12; q += 3) {   // 12, 3, 6, 9 o'clock markers
                const rad = q * (Math.PI * 2 / 12) - Math.PI / 2;
                const dotX = centerX + Math.cos(rad) * (baseRadius - 48);
                const dotY = centerY + Math.sin(rad) * (baseRadius - 48);
                ctx.beginPath();
                ctx.arc(dotX, dotY, 6, 0, 2 * Math.PI);
                ctx.fillStyle = '#fbe7c0';
                ctx.fill();
                // inner highlight
                ctx.shadowBlur = 4;
                ctx.beginPath();
                ctx.arc(dotX-1, dotY-1, 2.5, 0, 2 * Math.PI);
                ctx.fillStyle = '#fff6e5';
                ctx.fill();
            }

            // reset shadow for precision hands
            ctx.shadowBlur = 12;
            ctx.shadowColor = '#cfb280';
            ctx.shadowOffsetX = 0;
            ctx.shadowOffsetY = 1;

            // ---------- KINETIC HANDS (bold, layered, moving) ----------
            // ---- HOUR hand (wide, wedge style) ----
            ctx.save();
            ctx.translate(centerX, centerY);
            ctx.rotate(hourAngle);
            ctx.shadowBlur = 14;
            ctx.shadowColor = '#aa8b60';
            ctx.beginPath();
            ctx.moveTo(-14, 28);
            ctx.lineTo(0, -140);       // tip
            ctx.lineTo(14, 28);
            ctx.closePath();
            // metallic gradient
            const hourGrad = ctx.createLinearGradient(-20, -40, 20, 40);
            hourGrad.addColorStop(0, '#b8a77d');
            hourGrad.addColorStop(0.5, '#ead5b1');
            hourGrad.addColorStop(1, '#9f8b62');
            ctx.fillStyle = hourGrad;
            ctx.fill();
            // thin black outline (sharpness)
            ctx.shadowBlur = 6;
            ctx.strokeStyle = '#1e1f25';
            ctx.lineWidth = 1.5;
            ctx.stroke();
            ctx.restore();

            // ---- MINUTE hand (long blade) ----
            ctx.save();
            ctx.translate(centerX, centerY);
            ctx.rotate(minuteAngle);
            ctx.shadowBlur = 16;
            ctx.shadowColor = '#bc9f70';
            ctx.beginPath();
            ctx.moveTo(-9, 35);
            ctx.lineTo(0, -210);
            ctx.lineTo(9, 35);
            ctx.closePath();
            const minGrad = ctx.createLinearGradient(-12, -20, 12, 40);
            minGrad.addColorStop(0, '#9f8b6c');
            minGrad.addColorStop(0.6, '#f2dfc0');
            minGrad.addColorStop(1, '#ab946b');
            ctx.fillStyle = minGrad;
            ctx.fill();
            ctx.strokeStyle = '#252a33';
            ctx.lineWidth = 1.8;
            ctx.stroke();
            ctx.restore();

            // ---- SECOND hand (kinetic — fine, with circle counterweight + sweeping) ----
            ctx.save();
            ctx.translate(centerX, centerY);
            ctx.rotate(secondAngle);
            // long slim line
            ctx.shadowBlur = 18;
            ctx.shadowColor = '#efc48c';
            ctx.beginPath();
            ctx.moveTo(0, 30);
            ctx.lineTo(0, -230);
            ctx.lineWidth = 3.2;
            ctx.strokeStyle = '#fcedd2';
            ctx.stroke();

            // glowing circle at tip (kinetic burst)
            ctx.shadowBlur = 22;
            ctx.shadowColor = '#ffb468';
            ctx.beginPath();
            ctx.arc(0, -240, 9, 0, 2 * Math.PI);
            ctx.fillStyle = '#ffeecf';
            ctx.fill();
            // tiny center
            ctx.shadowBlur = 6;
            ctx.beginPath();
            ctx.arc(0, -240, 3.8, 0, 2 * Math.PI);
            ctx.fillStyle = '#ffffff';
            ctx.fill();

            // counterweight dot (back side)
            ctx.shadowBlur = 10;
            ctx.beginPath();
            ctx.arc(0, 44, 8, 0, 2 * Math.PI);
            ctx.fillStyle = '#ccb68b';
            ctx.fill();
            ctx.restore();

            // ---------- central hub (multi-layer) ----------
            ctx.shadowBlur = 20;
            ctx.shadowColor = '#b59b6b';
            ctx.beginPath();
            ctx.arc(centerX, centerY, 22, 0, 2 * Math.PI);
            ctx.fillStyle = '#40392e';
            ctx.fill();

            ctx.shadowBlur = 8;
            ctx.beginPath();
            ctx.arc(centerX, centerY, 16, 0, 2 * Math.PI);
            ctx.fillStyle = '#7b6f55';
            ctx.fill();

            ctx.shadowBlur = 14;
            ctx.beginPath();
            ctx.arc(centerX, centerY, 8, 0, 2 * Math.PI);
            ctx.fillStyle = '#eddbbd';
            ctx.fill();

            // tiny bright stud
            ctx.shadowBlur = 10;
            ctx.beginPath();
            ctx.arc(centerX-1, centerY-1, 3.5, 0, 2 * Math.PI);
            ctx.fillStyle = '#fff7e6';
            ctx.fill();

            // ---------- extra kinetic sparkles (tiny floating particles) ----------
            ctx.shadowBlur = 6;
            ctx.shadowColor = '#ffdcaa';
            for (let s = 0; s < 8; s++) {
                let angleSp = (s * 0.9 + Date.now() * 0.002) % (Math.PI * 2); // subtle drift
                let radPos = baseRadius - 70 + Math.sin(Date.now() * 0.005 + s) * 5;
                let x = centerX + Math.cos(angleSp) * radPos;
                let y = centerY + Math.sin(angleSp) * radPos;
                ctx.beginPath();
                ctx.arc(x, y, 2.2, 0, 2 * Math.PI);
                ctx.fillStyle = '#faeacb';
                ctx.fill();
            }

            // soft cap shadow reset
            ctx.shadowBlur = 0;
            ctx.shadowColor = 'transparent';
        }

        // animate loop — smooth automatic updates
        function animate() {
            drawClock();
            requestAnimationFrame(animate);
        }

        // start the infinite kinetic loop
        animate();

        // (optional) manual resize handler: nothing to do, canvas logical size fixed.
        // but if window or display changes, we keep canvas crisp. 
        // No extra action needed because CSS preserves aspect.
    })();
</script>
</body>
</html>