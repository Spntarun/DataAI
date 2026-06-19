document.addEventListener('DOMContentLoaded', () => {
    // 1. Drag & Drop Handling
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileInfo = document.querySelector('.file-info');
    const uploadBtn = document.getElementById('upload-btn');
    const spinner = document.querySelector('.spinner');
    const btnText = document.querySelector('.btn-text');

    if (dropZone && fileInput) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
        });

        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }

        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
        });

        fileInput.addEventListener('change', handleFiles);

        function handleFiles() {
            const files = fileInput.files;
            if (files.length > 0) {
                const file = files[0];
                const size = (file.size / (1024 * 1024)).toFixed(2);
                fileInfo.innerHTML = `Selected: <strong>${file.name}</strong> (${size} MB)`;
                fileInfo.style.display = 'block';
                uploadBtn.disabled = false;
            }
        }
    }

    // 2. Loading State on Form Submit
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', () => {
            uploadBtn.disabled = true;
            spinner.style.display = 'inline-block';
            btnText.innerText = 'Analyzing Data...';
            document.body.style.cursor = 'wait';
        });
    }

    // 3. Tab Switching for Column Analysis
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    if (tabBtns.length > 0) {
        tabBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const target = btn.dataset.target;
                
                // Remove active classes
                tabBtns.forEach(b => b.classList.remove('active'));
                tabContents.forEach(c => c.style.display = 'none');
                
                // Add active to selected
                btn.classList.add('active');
                const content = document.getElementById(`tab-${target}`);
                if (content) content.style.display = 'block';
            });
        });

        // Initialize first tab
        tabBtns[0].click();
    }

    // 4. Chart Modal/Lightbox (Simple Version)
    const charts = document.querySelectorAll('.chart-card img');
    if (charts.length > 0) {
        charts.forEach(img => {
            img.addEventListener('click', () => {
                // To keep it simple, we could open in new tab or enlarge
                // For a premium feel, let's create a full-screen overlay
                const overlay = document.createElement('div');
                overlay.style.cssText = `
                    position: fixed;
                    top: 0; left: 0; width: 100%; height: 100%;
                    background: rgba(0,0,0,0.9);
                    display: flex; align-items: center; justify-content: center;
                    z-index: 9999; cursor: pointer;
                `;
                
                const largeImg = document.createElement('img');
                largeImg.src = img.src;
                largeImg.style.maxWidth = '90%';
                largeImg.style.maxHeight = '90%';
                largeImg.style.borderRadius = '12px';
                largeImg.style.boxShadow = '0 0 50px rgba(0,0,0,0.5)';
                
                overlay.appendChild(largeImg);
                document.body.appendChild(overlay);
                
                overlay.onclick = () => document.body.removeChild(overlay);
            });
        });
    }

    // 5. Grid Animation on Load
    const observerOptions = {
        threshold: 0.1
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);

    document.querySelectorAll('.glass-card, .insight-card, .chart-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'all 0.6s cubic-bezier(0.16, 1, 0.3, 1)';
        observer.observe(el);
    });

    // 6. Accordion Logic (Only one open at a time)
    const accordions = document.querySelectorAll('.dashboard-accordion');
    accordions.forEach(acc => {
        acc.addEventListener('toggle', (e) => {
            if (acc.open) {
                accordions.forEach(otherAcc => {
                    if (otherAcc !== acc && otherAcc.open) {
                        otherAcc.open = false;
                    }
                });
            }
        });
    });
});
