document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('summarize-form');
    const textArea = document.getElementById('meeting-notes');
    const submitBtn = document.getElementById('submit-btn');
    const btnText = document.querySelector('.btn-text');
    const spinner = document.getElementById('spinner');

    const fileInput = document.getElementById('file-upload');
    const filePreviewContainer = document.getElementById('file-preview-container');

    const resultSection = document.getElementById('result-section');
    const summaryContent = document.getElementById('summary-content');
    const copyBtn = document.getElementById('copy-btn');
    const errorMessage = document.getElementById('error-message');

    // Make markdown parse lists and headings cleanly
    marked.setOptions({
        breaks: true,
        gfm: true,
    });

    // Track selected files manually to allow removal before submit
    let selectedFiles = [];

    // Form validation check
    function checkFormValidity() {
        const hasText = textArea.value.trim().length > 0;
        const hasFiles = selectedFiles.length > 0;
        submitBtn.disabled = !(hasText || hasFiles);
    }

    textArea.addEventListener('input', checkFormValidity);

    fileInput.addEventListener('change', (e) => {
        const files = Array.from(e.target.files);
        selectedFiles = [...selectedFiles, ...files];
        renderFilePreviews();
        checkFormValidity();
        // Reset file input so same file can be selected again if removed
        fileInput.value = '';
    });

    function renderFilePreviews() {
        filePreviewContainer.innerHTML = '';
        if (selectedFiles.length === 0) {
            filePreviewContainer.classList.add('hidden');
            return;
        }

        filePreviewContainer.classList.remove('hidden');
        selectedFiles.forEach((file, index) => {
            const chip = document.createElement('div');
            chip.className = 'file-chip';

            // Format size
            const sizeInMB = (file.size / (1024 * 1024)).toFixed(2);

            chip.innerHTML = `
                <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path><polyline points="13 2 13 9 20 9"></polyline></svg>
                <span class="file-name" title="${file.name}">${file.name}</span>
                <span class="file-size" style="font-size: 0.7rem; opacity: 0.6;">(${sizeInMB} MB)</span>
                <span class="file-chip-remove" data-index="${index}">
                    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                </span>
            `;
            filePreviewContainer.appendChild(chip);
        });

        // Add remove handlers
        document.querySelectorAll('.file-chip-remove').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const index = parseInt(e.currentTarget.getAttribute('data-index'));
                selectedFiles.splice(index, 1);
                renderFilePreviews();
                checkFormValidity();
            });
        });
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const notes = textArea.value.trim();
        if (!notes && selectedFiles.length === 0) return;

        // Reset UI states
        hideError();
        resultSection.classList.add('hidden');
        setLoadingState(true);

        try {
            // Build FormData for multipart request
            const formData = new FormData();
            formData.append('notes', notes);

            selectedFiles.forEach(file => {
                formData.append('files', file);
            });

            const response = await fetch('/api/summarize', {
                method: 'POST',
                // Note: Do NOT set Content-Type mapping when using FormData. 
                // The browser will automatically set 'multipart/form-data' with the correct boundary.
                body: formData,
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to generate summary');
            }

            // Success: Parse markdown and render
            const htmlContent = marked.parse(data.summary);
            summaryContent.innerHTML = htmlContent;

            // Store raw markdown in data attribute for copying
            summaryContent.setAttribute('data-raw', data.summary);

            resultSection.classList.remove('hidden');

            // Scroll to results smoothly
            resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

        } catch (error) {
            showError(error.message);
        } finally {
            setLoadingState(false);
        }
    });

    copyBtn.addEventListener('click', async () => {
        const rawText = summaryContent.getAttribute('data-raw');
        if (!rawText) return;

        try {
            await navigator.clipboard.writeText(rawText);

            // Visual feedback
            const originalHTML = copyBtn.innerHTML;
            copyBtn.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#4ade80" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>';

            setTimeout(() => {
                copyBtn.innerHTML = originalHTML;
            }, 2000);

        } catch (err) {
            console.error('Failed to copy text: ', err);
        }
    });

    function setLoadingState(isLoading) {
        if (isLoading) {
            submitBtn.disabled = true;
            btnText.textContent = 'Uploading & Analyzing...';
            spinner.classList.remove('hidden');
        } else {
            // Only re-enable if valid
            checkFormValidity();
            btnText.textContent = 'Generate Summary';
            spinner.classList.add('hidden');
        }
    }

    function showError(msg) {
        errorMessage.textContent = msg;
        errorMessage.classList.remove('hidden');
    }

    function hideError() {
        errorMessage.classList.add('hidden');
        errorMessage.textContent = '';
    }

    // Initial validation check
    checkFormValidity();
});
