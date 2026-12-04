document.addEventListener('DOMContentLoaded', () => {
    console.log('Faceless Studio AI — Live Cinema Workspace initialisiert.');

    // Tab switching in right sidebar
    const tabButtons = document.querySelectorAll('.tab-btn');
    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const targetTab = btn.getAttribute('data-tab');

            tabButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });

            if (targetTab === 'inspector') {
                document.getElementById('tabInspector').classList.add('active');
            } else if (targetTab === 'revisions') {
                document.getElementById('tabRevisions').classList.add('active');
            } else if (targetTab === 'providers') {
                document.getElementById('tabProviders').classList.add('active');
            }
        });
    });

    // Transport play/pause toggle
    const btnPlay = document.getElementById('btnPlay');
    let isPlaying = false;
    btnPlay.addEventListener('click', () => {
        isPlaying = !isPlaying;
        btnPlay.textContent = isPlaying ? '⏸' : '▶';
        if (isPlaying) {
            addActivityFeedItem('Wiedergabe gestartet (Timeline FPS: 30)');
        } else {
            addActivityFeedItem('Wiedergabe pausiert.');
        }
    });

    // New project button
    const btnNewProject = document.getElementById('btnNewProject');
    btnNewProject.addEventListener('click', () => {
        const title = prompt('Projektname eingeben:', 'Cinematic Documentary v2');
        if (title) {
            document.getElementById('projectTitleDisplay').textContent = title;
            addActivityFeedItem(`Neues Projekt erstellt: "${title}"`);
        }
    });

    // Run autonomous production button
    const btnRunAutonomous = document.getElementById('btnRunAutonomous');
    btnRunAutonomous.addEventListener('click', () => {
        addActivityFeedItem('Autonome Produktions-Runtime gestartet.');
        alert('Autonome Produktion läuft im Hintergrund (Multi-Agent Pipeline aktiv).');
    });

    // Export manifest button
    const btnExportManifest = document.getElementById('btnExportManifest');
    btnExportManifest.addEventListener('click', () => {
        addActivityFeedItem('Remotion Manifest erfolgreich exportiert.');
        alert('Manifest wurde generiert und unter /public/manifest.json gespeichert.');
    });

    // Helper to add feed item
    function addActivityFeedItem(text) {
        const feed = document.getElementById('activityFeed');
        const now = new Date();
        const timeStr = now.toTimeString().split(' ')[0];

        const item = document.createElement('div');
        item.className = 'feed-item';
        item.innerHTML = `<span class="feed-time">${timeStr}</span><span class="feed-text">${text}</span>`;
        feed.prepend(item);
    }

    // Fetch initial status from backend if available
    fetch('/api/studio/status')
        .then(res => res.json())
        .then(data => {
            console.log('Studio Status:', data);
            document.getElementById('connectionStatus').textContent = 'Online (Live)';
        })
        .catch(err => {
            console.warn('Backend nicht erreichbar, nutze lokalen Offline-Modus:', err);
            document.getElementById('connectionStatus').textContent = 'Offline (Lokal)';
            document.getElementById('connectionStatus').style.background = 'rgba(239, 68, 68, 0.15)';
            document.getElementById('connectionStatus').style.color = '#ef4444';
        });
});
