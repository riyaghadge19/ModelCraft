
        "use strict";

        /* ELEMENTS */

        const $ = id => document.getElementById(id);

        const sidebar = $("sidebar");
        const chatArea = $("chatArea");
        const chatMessages = $("chatMessages");
        const messageInput = $("messageInput");
        const composerFiles = $("composerFiles");

        const mediaOverlay = $("mediaOverlay");
        const mediaGrid = $("mediaGrid");
        const mediaEmpty = $("mediaEmpty");
        const fileInput = $("fileInput");
        const mediaDropZone = $("mediaDropZone");

        const historyContextMenu = $("historyContextMenu");

        /* STATE */

        let conversations = [];
        let currentConversationId = null;
        let selectedFiles = [];
        let activeMediaFilter = "all";
        let contextConversationId = null;
        let currentModel = "Auto Model";

        const STORAGE_KEY = "modelcraft_conversations_v1";
const API_BASE = window.MODELCRAFT_API_URL || "http://127.0.0.1:8001";

        /* UTILITIES */

        function makeId() {
            return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
        }

        function escapeHTML(value) {
            return String(value).replace(/[&<>"']/g, char => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"
            })[char]);
        }

        function formatSize(bytes) {
            if (bytes < 1024) return bytes + " B";
            if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
            if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + " MB";
            return (bytes / (1024 * 1024 * 1024)).toFixed(2) + " GB";
        }

        function getExtension(name) {
            const parts = name.split(".");
            return parts.length > 1 ? parts.pop().slice(0, 7) : "FILE";
        }

        function showToast(message) {
            const toast = $("toast");
            toast.textContent = message;
            toast.classList.add("show");

            clearTimeout(showToast.timer);
            showToast.timer = setTimeout(() => {
                toast.classList.remove("show");
            }, 2300);
        }

        function saveConversations() {
            try {
                localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
            } catch (error) {
                showToast("Unable to save conversation history.");
            }
        }

        function getCurrentConversation() {
            return conversations.find(item => item.id === currentConversationId);
        }

        /* CONVERSATIONS */

        function createConversation() {
            const conversation = {
                id: makeId(),
                backendId: null,
                title: "New conversation",
                pinned: false,
                updatedAt: Date.now(),
                messages: []
            };

            conversations.unshift(conversation);
            currentConversationId = conversation.id;

            saveConversations();
            renderHistory();
            renderMessages();
        }

        function newChat() {
            createConversation();
            messageInput.focus();
        }

        function openConversation(id) {
            const conversation = conversations.find(item => item.id === id);
            if (!conversation) return;

            currentConversationId = id;
            conversation.updatedAt = Date.now();

            renderHistory();
            renderMessages();
            saveConversations();

            if (window.innerWidth <= 760) {
                sidebar.classList.add("collapsed");
            }
        }

        function deleteConversation(id) {
            conversations = conversations.filter(item => item.id !== id);

            if (currentConversationId === id) {
                if (conversations.length) {
                    currentConversationId = conversations[0].id;
                } else {
                    createConversation();
                    return;
                }
            }

            saveConversations();
            renderHistory();
            renderMessages();
        }

        function renameConversation(id) {
            const conversation = conversations.find(item => item.id === id);
            if (!conversation) return;

            const title = prompt("Enter a new conversation name:", conversation.title);

            if (title && title.trim()) {
                conversation.title = title.trim().slice(0, 70);
                saveConversations();
                renderHistory();
            }
        }

        function togglePin(id) {
            const conversation = conversations.find(item => item.id === id);
            if (!conversation) return;

            conversation.pinned = !conversation.pinned;
            saveConversations();
            renderHistory();
        }

        function renderHistory() {
            const pinned = $("pinnedHistory");
            const recent = $("recentHistory");

            pinned.innerHTML = "";
            recent.innerHTML = "";

            const pinnedItems = conversations.filter(item => item.pinned);
            const recentItems = conversations.filter(item => !item.pinned);

            if (!pinnedItems.length) {
                pinned.innerHTML = '<div style="padding:8px 10px;color:#a0a5b3;font-size:11px;">No pinned conversations</div>';
            }

            if (!recentItems.length) {
                recent.innerHTML = '<div style="padding:8px 10px;color:#a0a5b3;font-size:11px;">No recent conversations</div>';
            }

            pinnedItems.forEach(item => pinned.appendChild(createHistoryElement(item)));
            recentItems.forEach(item => recent.appendChild(createHistoryElement(item)));
        }

        function createHistoryElement(conversation) {
            const element = document.createElement("div");

            element.className = "history-item" +
                (conversation.id === currentConversationId ? " active" : "");

            const title = document.createElement("span");
            title.className = "history-title";
            title.textContent = conversation.title;

            const menu = document.createElement("button");
            menu.className = "history-menu";
            menu.textContent = "...";
            menu.setAttribute("aria-label", "Conversation options");

            menu.addEventListener("click", event => {
                event.stopPropagation();
                contextConversationId = conversation.id;

                const rect = menu.getBoundingClientRect();

                historyContextMenu.style.display = "block";
                historyContextMenu.style.left = Math.min(rect.left, window.innerWidth - 155) + "px";
                historyContextMenu.style.top = Math.min(rect.bottom + 5, window.innerHeight - 130) + "px";
            });

            element.appendChild(title);
            element.appendChild(menu);

            element.addEventListener("click", () => {
                openConversation(conversation.id);
            });

            return element;
        }

        historyContextMenu.addEventListener("click", event => {
            const action = event.target.dataset.action;
            if (!action || !contextConversationId) return;

            const id = contextConversationId;

            if (action === "pin") togglePin(id);
            if (action === "rename") renameConversation(id);

            if (action === "delete") {
                if (confirm("Delete this conversation?")) {
                    deleteConversation(id);
                }
            }

            historyContextMenu.style.display = "none";
        });

        document.addEventListener("click", event => {
            if (!historyContextMenu.contains(event.target)) {
                historyContextMenu.style.display = "none";
            }
        });

        /* CHAT DISPLAY */

        function renderWelcome() {
            chatMessages.innerHTML = `
        <div class="welcome">
            <div class="welcome-label">YOUR AI WORKSPACE</div>

            <h1>Think beyond<br><span>the ordinary.</span></h1>

            <p>
                One intelligent workspace for conversations, ideas, files,
                research and problem-solving.
            </p>

            <div class="prompt-grid">

                <button class="prompt-card" data-prompt="Explain a complex topic in simple terms.">
                    <strong>Understand anything</strong>
                    <span>Break down complex concepts into clear explanations.</span>
                </button>

                <button class="prompt-card" data-prompt="Help me brainstorm some creative and practical ideas.">
                    <strong>Explore new ideas</strong>
                    <span>Brainstorm, develop and refine your thinking.</span>
                </button>

                <button class="prompt-card" data-prompt="Help me write and improve this content.">
                    <strong>Create something</strong>
                    <span>Work on writing, planning and creative tasks.</span>
                </button>

                <button class="prompt-card" data-prompt="Help me understand and debug this code.">
                    <strong>Build and solve</strong>
                    <span>Explore technical problems and work through solutions.</span>
                </button>

            </div>
        </div>
    `;

            chatMessages.querySelectorAll("[data-prompt]").forEach(button => {
                button.addEventListener("click", () => {
                    messageInput.value = button.dataset.prompt;
                    messageInput.focus();
                    autoResizeInput();
                });
            });
        }

        function renderMessages() {
            const conversation = getCurrentConversation();

            if (!conversation || !conversation.messages.length) {
                renderWelcome();
                return;
            }

            chatMessages.innerHTML = "";

            conversation.messages.forEach(message => {
                const element = document.createElement("div");

                element.className = "message " +
                    (message.role === "user" ? "user" : "assistant");

                const avatar = document.createElement("div");
                avatar.className = "message-avatar";
                avatar.textContent = message.role === "user" ? "U" : "M";

                const content = document.createElement("div");
                content.className = "message-content";

                const author = document.createElement("div");
                author.className = "message-author";
                author.textContent = message.role === "user" ? "You" : "ModelCraft";

                const bubble = document.createElement("div");
                bubble.className = "message-bubble";
                bubble.textContent = message.content;

                content.appendChild(author);
                content.appendChild(bubble);

                if (message.files && message.files.length) {
                    const attachments = document.createElement("div");
                    attachments.className = "message-attachments";

                    message.files.forEach(file => {
                        const chip = document.createElement("div");
                        chip.className = "attachment-chip";
                        chip.textContent = file.name;
                        attachments.appendChild(chip);
                    });

                    content.appendChild(attachments);
                }
                const actions = document.createElement("div");
                actions.className = "message-actions";

                const copy = document.createElement("button");
                copy.className = "copy-message-button";
                copy.type = "button";
                copy.setAttribute("aria-label", "Copy message");
                copy.title = "Copy message";
                copy.innerHTML = `
                    <svg viewBox="0 0 24 24" width="16" height="16"
                         fill="none" stroke="currentColor"
                         stroke-width="1.8" stroke-linecap="round"
                         stroke-linejoin="round" aria-hidden="true">
                        <rect x="8" y="8" width="12" height="12" rx="2"></rect>
                        <path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"></path>
                    </svg>
                `;

                copy.addEventListener("click", async () => {
                    try {
                        await navigator.clipboard.writeText(message.content);
                        showToast("Message copied.");
                    } catch {
                        showToast("Unable to copy message.");
                    }
                });

                actions.appendChild(copy);
                content.appendChild(actions);
                element.appendChild(avatar);
                element.appendChild(content);

                chatMessages.appendChild(element);
            });

            scrollToBottom();
        }

        function scrollToBottom() {
            requestAnimationFrame(() => {
                chatArea.scrollTop = chatArea.scrollHeight;
            });
        }

        /* CHAT MESSAGES */

        function addMessage(role, content, files = []) {
            const conversation = getCurrentConversation();
            if (!conversation) return;

            conversation.messages.push({
                id: makeId(),
                role,
                content,
                files: files.map(file => ({
                    name: file.name,
                    size: file.size,
                    type: file.type
                })),
                timestamp: Date.now()
            });

            conversation.updatedAt = Date.now();

            if (conversation.title === "New conversation" && role === "user") {
                conversation.title = content.slice(0, 38) || "New conversation";
            }

            conversations.sort((a, b) => b.updatedAt - a.updatedAt);

            saveConversations();
            renderHistory();
            renderMessages();
        }

        function sendMessage() {
            const text = messageInput.value.trim();

            if (!text && !selectedFiles.length) return;

            if (!currentConversationId) createConversation();

            const filesToSend = [...selectedFiles];
            const message = text || "Please review the attached files.";

            addMessage("user", message, filesToSend);

            messageInput.value = "";
            autoResizeInput();

            selectedFiles = [];
            renderComposerFiles();
            renderMedia();

            sendToBackend(message, filesToSend);
        }
        function sendMediaMessage() {
            const question = $("mediaQuestion").value.trim();

            if (!selectedFiles.length && !question) {
                showToast("Choose files or enter a question first.");
                return;
            }

            if (!currentConversationId) {
                createConversation();
            }

            $("mediaQuestion").value = "";
            closeMediaWorkspace();
            sendMessageWithText(question || "Please review these attached files.");
        }

        function sendMessageWithText(text) {
            if (!currentConversationId) createConversation();

            const filesToSend = [...selectedFiles];

            addMessage("user", text, filesToSend);

            selectedFiles = [];
            renderComposerFiles();
            renderMedia();

            sendToBackend(text, filesToSend);
        }

        async function sendToBackend(message, files = []) {
            const conversation = getCurrentConversation();
            if (!conversation) return;

            const assistantMessage = {
                id: makeId(),
                role: "assistant",
                content: "Thinking...",
                files: [],
                timestamp: Date.now()
            };

            conversation.messages.push(assistantMessage);
            renderMessages();
            saveConversations();

            showToast(files.length
                ? "ModelCraft is processing your attachments..."
                : "ModelCraft is thinking..."
            );

            try {
                let response;

                if (files.length) {
                    const formData = new FormData();
                    formData.append("message", message);

                    if (Number.isInteger(conversation.backendId)) {
                        formData.append(
                            "conversation_id",
                            String(conversation.backendId)
                        );
                    }

                    files.forEach(file => {
                        formData.append("files", file, file.name);
                    });

                    response = await fetch(`${API_BASE}/api/chat/upload`, {
                        method: "POST",
                        body: formData
                    });
                } else {
                    const payload = { message };

                    if (Number.isInteger(conversation.backendId)) {
                        payload.conversation_id = conversation.backendId;
                    }

                    response = await fetch(`${API_BASE}/api/chat`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(payload)
                    });
                }

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.detail || "AI request failed.");
                }

                conversation.backendId = data.conversation_id;
                assistantMessage.content = data.response;
                assistantMessage.backendMessageId = data.assistant_message_id;
                assistantMessage.model = data.model;
                assistantMessage.attachments = data.attachments || null;
                assistantMessage.timestamp = Date.now();

                conversation.updatedAt = Date.now();

                conversations.sort((a, b) => b.updatedAt - a.updatedAt);

                saveConversations();
                renderHistory();
                renderMessages();

                showToast(files.length
                    ? "Attachments processed successfully."
                    : "Response generated successfully."
                );

            } catch (error) {
                assistantMessage.content =
                    `Unable to generate a response: ${error.message}`;
                conversation.updatedAt = Date.now();

                saveConversations();
                renderMessages();

                showToast("Unable to process your request.");
                console.error("ModelCraft API error:", error);
            }
        }
        /* TYPING */

        function autoResizeInput() {
            messageInput.style.height = "auto";
            messageInput.style.height = Math.min(messageInput.scrollHeight, 160) + "px";
        }

        messageInput.addEventListener("input", autoResizeInput);

        messageInput.addEventListener("keydown", event => {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        });

        /* FILE HANDLING */

        function addFiles(files) {
            const incoming = Array.from(files);
            const allowedExtensions = [
                "jpg", "jpeg", "png", "webp",
                "mp4", "mov", "docx", "pdf"
            ];

            incoming.forEach(file => {
                const category = getFileCategory(file);

                if (category === "other") {
                    showToast("Unsupported file. Use JPG, PNG, WEBP, MP4, MOV, DOCX or PDF.");
                    return;
                }

                const duplicate = selectedFiles.some(existing =>
                    existing.name === file.name &&
                    existing.size === file.size &&
                    existing.lastModified === file.lastModified
                );

                if (!duplicate && selectedFiles.length >= 5) {
                    showToast("You can attach a maximum of 5 files.");
                    return;
                }

                if (!duplicate) {
                    selectedFiles.push(file);
                }
            });

            renderComposerFiles();
            renderMedia();
        }

        function removeFile(index) {
            selectedFiles.splice(index, 1);
            renderComposerFiles();
            renderMedia();
        }

        function clearFiles() {
            selectedFiles = [];
            renderComposerFiles();
            renderMedia();
        }

        function renderComposerFiles() {
            composerFiles.innerHTML = "";

            selectedFiles.forEach((file, index) => {
                const chip = document.createElement("div");
                chip.className = "composer-file";

                const name = document.createElement("span");
                name.textContent = file.name;

                const remove = document.createElement("button");
                remove.textContent = "Remove";
                remove.addEventListener("click", () => removeFile(index));

                chip.appendChild(name);
                chip.appendChild(remove);

                composerFiles.appendChild(chip);
            });
        }

        function getFileCategory(file) {
            const extension = getExtension(file.name).toLowerCase();
            const type = (file.type || "").toLowerCase();

            if (
                ["jpg", "jpeg", "png", "webp"].includes(extension) ||
                ["image/jpeg", "image/png", "image/webp"].includes(type)
            ) return "image";

            if (
                ["mp4", "mov"].includes(extension) ||
                ["video/mp4", "video/quicktime"].includes(type)
            ) return "video";

            if (["docx", "pdf"].includes(extension)) {
                return "document";
            }

            return "other";
        }

        function renderMedia() {
            mediaGrid.innerHTML = "";

            const visible = selectedFiles
                .map((file, index) => ({ file, index }))
                .filter(item => {
                    return activeMediaFilter === "all" ||
                        getFileCategory(item.file) === activeMediaFilter;
                });

            $("mediaCount").textContent =
                visible.length + (visible.length === 1 ? " file" : " files") +
                " displayed";

            mediaEmpty.style.display = selectedFiles.length ? "none" : "flex";

            visible.forEach(item => {
                const file = item.file;
                const index = item.index;

                const card = document.createElement("div");
                card.className = "media-card";

                const preview = document.createElement("div");
                preview.className = "media-preview";

                const category = getFileCategory(file);

                if (category === "image") {
                    const image = document.createElement("img");
                    image.src = URL.createObjectURL(file);
                    image.alt = file.name;
                    preview.appendChild(image);

                } else if (category === "video") {
                    const video = document.createElement("video");
                    video.src = URL.createObjectURL(file);
                    video.controls = true;
                    preview.appendChild(video);

                } else {
                    const filePreview = document.createElement("div");
                    filePreview.className = "file-preview";

                    const extension = document.createElement("span");
                    extension.className = "file-extension";
                    extension.textContent = getExtension(file.name);

                    const description = document.createElement("small");
                    description.textContent = "File attached";

                    filePreview.appendChild(extension);
                    filePreview.appendChild(description);
                    preview.appendChild(filePreview);
                }

                const info = document.createElement("div");
                info.className = "media-card-info";

                const name = document.createElement("div");
                name.className = "media-card-name";
                name.textContent = file.name;
                name.title = file.name;

                const size = document.createElement("div");
                size.className = "media-card-size";
                size.textContent = formatSize(file.size);

                info.appendChild(name);
                info.appendChild(size);

                const remove = document.createElement("button");
                remove.className = "media-card-remove";
                remove.textContent = "Remove";
                remove.addEventListener("click", () => removeFile(index));

                card.appendChild(preview);
                card.appendChild(info);
                card.appendChild(remove);

                mediaGrid.appendChild(card);
            });
        }

        /* MEDIA FILTERS */

        document.querySelectorAll(".media-tab").forEach(tab => {
            tab.addEventListener("click", () => {
                document.querySelectorAll(".media-tab").forEach(item => {
                    item.classList.remove("active");
                });

                tab.classList.add("active");
                activeMediaFilter = tab.dataset.filter;

                renderMedia();
            });
        });

        /* MEDIA WORKSPACE */

        function openMediaWorkspace() {
            mediaOverlay.classList.add("open");
            document.body.style.overflow = "hidden";
            renderMedia();
        }

        function closeMediaWorkspace() {
            mediaOverlay.classList.remove("open");
            document.body.style.overflow = "";
        }

        $("openMediaBtn").addEventListener("click", openMediaWorkspace);
        $("closeMediaBtn").addEventListener("click", closeMediaWorkspace);

        $("chooseFilesBtn").addEventListener("click", () => {
            fileInput.click();
        });

        fileInput.addEventListener("change", event => {
            addFiles(event.target.files);
            fileInput.value = "";
        });

        $("clearFilesBtn").addEventListener("click", clearFiles);

        $("sendMediaQuestion").addEventListener("click", sendMediaMessage);

        $("mediaQuestion").addEventListener("keydown", event => {
            if (event.key === "Enter") {
                event.preventDefault();
                sendMediaMessage();
            }
        });

        /* DRAG AND DROP */

        mediaDropZone.addEventListener("dragover", event => {
            event.preventDefault();
            mediaEmpty.classList.add("dragover");
        });

        mediaDropZone.addEventListener("dragleave", event => {
            if (!mediaDropZone.contains(event.relatedTarget)) {
                mediaEmpty.classList.remove("dragover");
            }
        });

        mediaDropZone.addEventListener("drop", event => {
            event.preventDefault();
            mediaEmpty.classList.remove("dragover");

            if (event.dataTransfer.files.length) {
                addFiles(event.dataTransfer.files);
            }
        });

        document.addEventListener("dragover", event => {
            event.preventDefault();
        });

        document.addEventListener("drop", event => {
            if (!mediaOverlay.classList.contains("open")) {
                event.preventDefault();

                if (event.dataTransfer.files.length) {
                    addFiles(event.dataTransfer.files);
                    showToast("Files added to your conversation.");
                }
            }
        });

        /* MODEL SELECTOR */

        $("modelTrigger").addEventListener("click", event => {
            event.stopPropagation();
            $("modelDropdown").classList.toggle("show");
        });

        document.querySelectorAll(".model-option").forEach(option => {
            option.addEventListener("click", () => {
                currentModel = option.dataset.model;
                $("selectedModel").textContent = currentModel;
                $("modelDropdown").classList.remove("show");

                showToast(currentModel + " selected in the prototype.");
            });
        });

        document.addEventListener("click", event => {
            if (!$("modelDropdown").contains(event.target) &&
                !$("modelTrigger").contains(event.target)) {
                $("modelDropdown").classList.remove("show");
            }
        });

        /* SIDEBAR */

        $("sidebarToggle").addEventListener("click", () => {
            sidebar.classList.toggle("collapsed");
        });

        $("newChatBtn").addEventListener("click", newChat);

        /* FULLSCREEN */

        $("fullscreenBtn").addEventListener("click", async () => {
            try {
                if (!document.fullscreenElement) {
                    await document.documentElement.requestFullscreen();
                } else {
                    await document.exitFullscreen();
                }
            } catch {
                showToast("Fullscreen is not available in this browser.");
            }
        });

        document.addEventListener("fullscreenchange", () => {
            $("fullscreenBtn").textContent =
                document.fullscreenElement ? "Exit full screen" : "Full screen";
        });

        /* KEYBOARD SHORTCUTS */

        document.addEventListener("keydown", event => {
            if (event.key === "Escape") {
                if (mediaOverlay.classList.contains("open")) {
                    closeMediaWorkspace();
                }

                historyContextMenu.style.display = "none";
                $("modelDropdown").classList.remove("show");
            }

            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
                event.preventDefault();
                newChat();
            }
        });

        /* INITIALIZATION */

        function loadConversations() {
            try {
                const saved = localStorage.getItem(STORAGE_KEY);

                if (saved) {
                    const parsed = JSON.parse(saved);

                    if (Array.isArray(parsed)) {
                        conversations = parsed;
                    }
                }
            } catch {
                conversations = [];
            }

            if (!conversations.length) {
                createConversation();
                return;
            }

            conversations.sort((a, b) => b.updatedAt - a.updatedAt);

            currentConversationId = conversations[0].id;

            renderHistory();
            renderMessages();
        }

        loadConversations();
        renderComposerFiles();
        renderMedia();

    

