// MatsyaRoute - Client-Side JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initBidCalculator();
    initCountdowns();
    initConfirmDialogs();
});

// === Bid Calculator ===
function initBidCalculator() {
    const qtyInput = document.getElementById('bid-quantity');
    const priceInput = document.getElementById('bid-price');
    const totalDisplay = document.getElementById('bid-total');
    if (!qtyInput || !priceInput || !totalDisplay) return;

    const calculate = () => {
        const qty = parseFloat(qtyInput.value) || 0;
        const price = parseFloat(priceInput.value) || 0;
        const total = qty * price;
        totalDisplay.textContent = '\u20B9' + total.toLocaleString('en-IN', {
            minimumFractionDigits: 2, maximumFractionDigits: 2
        });
    };
    qtyInput.addEventListener('input', calculate);
    priceInput.addEventListener('input', calculate);
}

// === ETA Countdown Timers ===
function initCountdowns() {
    const countdowns = document.querySelectorAll('[data-countdown]');
    countdowns.forEach(el => {
        const targetTime = new Date(el.dataset.countdown).getTime();
        const update = () => {
            const diff = targetTime - Date.now();
            if (diff <= 0) { el.innerHTML = '<span class="text-success fw-bold">Arrived!</span>'; return; }
            const h = Math.floor(diff / 3600000);
            const m = Math.floor((diff % 3600000) / 60000);
            el.textContent = h > 0 ? h + 'h ' + m + 'm' : m + 'm';
            if (diff < 1800000) el.classList.add('text-warning', 'fw-bold');
        };
        update();
        setInterval(update, 60000);
    });
}

// === Confirm Dialogs ===
function initConfirmDialogs() {
    document.querySelectorAll('[data-confirm]').forEach(el => {
        el.addEventListener('click', function(e) {
            if (!confirm(this.dataset.confirm)) e.preventDefault();
        });
    });
}

// === Auto-dismiss flash messages ===
setTimeout(() => {
    document.querySelectorAll('.alert-dismissible').forEach(alert => {
        setTimeout(() => {
            try { new bootstrap.Alert(alert).close(); } catch(e) {}
        }, 5000);
    });
}, 500);
