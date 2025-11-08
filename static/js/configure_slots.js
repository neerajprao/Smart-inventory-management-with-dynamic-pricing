// Add a new slot
function addNewSlot() {
    if (!confirm('Are you sure you want to add a new manual slot?')) {
        return;
    }
    
    fetch('/api/add_slot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    }).then(response => response.json())
    .then(data => {
        if (data.success) {
            const newSlot = data.slot;
            const newSlotHTML = createSlotFormHTML(newSlot);
            document.querySelector('.row.g-4').insertAdjacentHTML('beforeend', newSlotHTML);
            showToast(`Successfully added new Slot ${newSlot.id}!`, 'success');
        } else {
            showToast('Error adding new slot: ' + data.error, 'error');
        }
    }).catch(error => {
        showToast('A network error occurred: ' + error.message, 'error');
    });
}

// Generate HTML for a slot form
function createSlotFormHTML(slot) {
    return `
    <div class="col-lg-4 col-md-6" id="slot-card-${slot.id}">
        <div class="config-card p-4 manual-slot-card">
            <div class="slot-header">
                <div class="d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="fas fa-box me-2"></i>Slot ${slot.id}</h5>
                    <span class="manual-badge"><i class="fas fa-hand-paper me-1"></i>Manual</span>
                </div>
            </div>
            <form id="slotForm${slot.id}">
                <div class="mb-3">
                    <label class="form-label fw-semibold"><i class="fas fa-tag me-1"></i>Product Name</label>
                    <input type="text" class="form-control" id="itemName${slot.id}" value="${slot.item_name}" placeholder="Enter product name" required>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold"><i class="fas fa-ruler me-1"></i>Measurement Unit</label>
                    <select class="form-select" id="unit${slot.id}">
                        <option value="Kg" ${slot.unit === 'Kg' ? 'selected' : ''}>Kilograms (Kg)</option>
                        <option value="Liters" ${slot.unit === 'Liters' ? 'selected' : ''}>Liters (L)</option>
                        <option value="Packets" ${slot.unit === 'Packets' ? 'selected' : ''}>Packets</option>
                    </select>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold"><i class="fas fa-rupee-sign me-1"></i>Price per Unit (₹)</label>
                    <input type="number" class="form-control" id="pricePerUnit${slot.id}" value="${slot.price_per_unit}" min="0" step="0.01" placeholder="0.00" required>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold"><i class="fas fa-weight-hanging me-1"></i>Current Quantity</label>
                    <input type="number" class="form-control" id="currentQuantity${slot.id}" value="${slot.current_quantity}" min="0" step="0.01" placeholder="0.00" required>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold"><i class="fas fa-exclamation-triangle me-1"></i>Low Stock Threshold (%)</label>
                    <input type="number" class="form-control" id="threshold${slot.id}" value="${slot.threshold * 100}" min="5" max="50" step="5" required>
                    <div class="form-text">Alert when stock falls below this percentage</div>
                </div>
                <div class="d-grid">
                    <button type="button" class="btn save-btn text-white" data-slot-id="${slot.id}"><i class="fas fa-save me-1"></i>Save Configuration</button>
                </div>
            </form>
            <div class="mt-3 pt-3 border-top">
                <div class="row text-center">
                    <div class="col-6">
                        <small class="text-muted d-block">Total Value</small>
                        <strong class="text-primary">₹${(slot.current_quantity * slot.price_per_unit).toFixed(2)}</strong>
                    </div>
                    <div class="col-6">
                        <small class="text-muted d-block">Status</small>
                        <span class="badge bg-secondary">Empty</span>
                    </div>
                </div>
            </div>
        </div>
    </div>`;
}

// Save individual slot
function saveSlot(slotId) {
    try {
        console.log(`Saving slot ${slotId}...`);
        
        const form = document.getElementById(`slotForm${slotId}`);
        if (!form) {
            throw new Error(`Could not find the form for slot ${slotId}.`);
        }
        
        const dataToSend = {
            slot_id: slotId, 
            item_name: document.getElementById(`itemName${slotId}`).value,
            unit: document.getElementById(`unit${slotId}`).value,
            price_per_unit: parseFloat(document.getElementById(`pricePerUnit${slotId}`).value),
            current_quantity: parseFloat(document.getElementById(`currentQuantity${slotId}`).value),
            threshold: parseFloat(document.getElementById(`threshold${slotId}`).value) / 100
        };
        
        // This checks if any of the numbers are invalid.
        if (isNaN(dataToSend.price_per_unit) || isNaN(dataToSend.current_quantity) || isNaN(dataToSend.threshold)) {
            throw new Error('Please ensure all number fields (Price, Quantity, Threshold) are filled correctly.');
        }
        
        console.log(`Sending data for slot ${slotId}:`, dataToSend);
        
        fetch('/api/update_slot', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(dataToSend)
        })
        .then(response => {
            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                alert('Could not save data. This is often due to a session timeout. Please log out and log back in.');
                return Promise.reject(new Error('Invalid response from server: Not JSON. Likely a session timeout.'));
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                const successMessage = data.message || `Slot ${slotId} configured successfully!`;
                showToast(successMessage, 'success');
                updateSlotStatus(slotId, data.slot);
            } else {
                throw new Error(data.error || 'An unknown error occurred.');
            }
        }).catch(error => {
            // Re-throw the error to be caught by the outer catch block
            throw error;
        });
    } catch (e) {
        alert('A critical error occurred while trying to save:\n\n' + e.message);
        console.error('Critical save error:', e);
    }
}

// Save all slots
function saveAllSlots() {
    const slotForms = document.querySelectorAll('form[id^="slotForm"]');
    if (!confirm(`Are you sure you want to save all ${slotForms.length} slots?`)) {
        return;
    }
    
    const promises = Array.from(slotForms).map(form => {
        const slotId = parseInt(form.id.replace('slotForm', ''));
        const itemName = document.getElementById(`itemName${slotId}`).value;
        const unit = document.getElementById(`unit${slotId}`).value;
        const pricePerUnit = parseFloat(document.getElementById(`pricePerUnit${slotId}`).value);
        const currentQuantity = parseFloat(document.getElementById(`currentQuantity${slotId}`).value);
        const threshold = parseFloat(document.getElementById(`threshold${slotId}`).value) / 100;

        return fetch('/api/update_slot', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                slot_id: slotId, item_name: itemName, unit: unit,
                price_per_unit: pricePerUnit, current_quantity: currentQuantity, threshold: threshold
            })
        }).then(response => {
            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                // We can't show an alert for every single failure, so we'll handle it in the final catch.
                return Promise.reject(new Error('Session timeout or server error.'));
            }
            return response.json();
        }).then(data => {
            if (data.success) {
                updateSlotStatus(slotId, data.slot);
                return { success: true, slotId: slotId };
            } else {
                throw new Error(data.error || `Unknown error saving slot ${slotId}`);
            }
        });
    });

    Promise.allSettled(promises)
        .then(results => {
            const successfulSaves = results.filter(r => r.status === 'fulfilled').length;
            const failedSaves = results.length - successfulSaves;

            if (failedSaves === 0) {
                showToast(`Successfully saved all ${results.length} slots!`, 'success');
            } else {
                showToast(`Saved ${successfulSaves} slots. ${failedSaves} failed. Please check session and reload.`, 'error');
            }
        });
}

// Reset all slots
function resetAllSlots() {
    if (confirm('Are you sure you want to reset all slot configurations? This will clear all product data.')) {
        document.querySelectorAll('form[id^="slotForm"]').forEach(form => {
            const slotId = form.id.replace('slotForm', '');
            if (document.getElementById(`itemName${slotId}`)) {
                document.getElementById(`itemName${slotId}`).value = '';
                document.getElementById(`unit${slotId}`).value = 'Kg';
                document.getElementById(`pricePerUnit${slotId}`).value = '0';
                document.getElementById(`currentQuantity${slotId}`).value = '0';
                document.getElementById(`threshold${slotId}`).value = '20';

                // Also reset the status display
                const statusContainer = form.nextElementSibling; // The div after the form
                if (statusContainer) {
                    statusContainer.querySelector('.text-primary').textContent = '₹0.00';
                    const badge = statusContainer.querySelector('.badge');
                    badge.className = 'badge bg-secondary';
                    badge.textContent = 'Empty';
                }
            }
        });
        showToast('All slots have been reset on the page. Click "Save All Changes" to make it permanent.', 'info');
    }
}

// Refresh data from dashboard
function refreshFromDashboard() {
    fetch('/api/inventory')
        .then(response => response.json())
        .then(data => {
            data.slots.forEach(slot => {
                document.getElementById(`itemName${slot.id}`).value = slot.item_name || '';
                document.getElementById(`unit${slot.id}`).value = slot.unit;
                document.getElementById(`pricePerUnit${slot.id}`).value = slot.price_per_unit;
                document.getElementById(`currentQuantity${slot.id}`).value = slot.current_quantity;
                document.getElementById(`threshold${slot.id}`).value = slot.threshold * 100;
                updateSlotStatus(slot.id, slot);
            });
            showToast('Data refreshed from dashboard', 'success');
        });
}

// Update slot status display
function updateSlotStatus(slotId, slot) {
    const totalValue = (slot.current_quantity * slot.price_per_unit).toFixed(2);
    const statusElement = document.querySelector(`#slotForm${slotId}`).parentElement.querySelector('.border-top .col-6:first-child strong`);
    const badgeElement = document.querySelector(`#slotForm${slotId}`).parentElement.querySelector('.border-top .col-6:last-child .badge');
    
    if (statusElement) statusElement.textContent = '₹' + totalValue;
    
    if (badgeElement) {
        if (slot.current_quantity === 0) {
            badgeElement.className = 'badge bg-secondary';
            badgeElement.textContent = 'Empty';
        } else if (slot.current_quantity < slot.initial_quantity * slot.threshold) {
            badgeElement.className = 'badge bg-danger';
            badgeElement.textContent = 'Low Stock';
        } else {
            badgeElement.className = 'badge bg-success';
            badgeElement.textContent = 'In Stock';
        }
    }
}

// Show toast notification
function showToast(message, type) {
    const toast = document.getElementById('saveToast');
    const toastMessage = document.getElementById('toastMessage');
    const toastHeader = toast.querySelector('.toast-header i');
    
    toastMessage.textContent = message;
    
    if (type === 'success') {
        toastHeader.className = 'fas fa-check-circle text-success me-2';
        toast.querySelector('.toast-header strong').textContent = 'Success';
    } else if (type === 'error') {
        toastHeader.className = 'fas fa-exclamation-triangle text-danger me-2';
        toast.querySelector('.toast-header strong').textContent = 'Error';
    } else {
        toastHeader.className = 'fas fa-info-circle text-info me-2';
        toast.querySelector('.toast-header strong').textContent = 'Info';
    }
    
    new bootstrap.Toast(toast).show();
}

// This is the main entry point that attaches all the event listeners.
document.addEventListener('DOMContentLoaded', function() {
    // Attach event listener for individual save buttons
    document.querySelectorAll('button[data-slot-id]').forEach(button => {
        button.addEventListener('click', function() {
            const slotId = this.getAttribute('data-slot-id');
            saveSlot(slotId);
        });
    });

    // Attach event listeners for bulk action buttons
    document.getElementById('addNewSlotBtn').addEventListener('click', addNewSlot);
    document.getElementById('saveAllBtn').addEventListener('click', saveAllSlots);
    document.getElementById('resetAllBtn').addEventListener('click', resetAllSlots);
    document.getElementById('refreshBtn').addEventListener('click', refreshFromDashboard);

    const forms = document.querySelectorAll('form[id^="slotForm"]');
    forms.forEach(form => {
        const inputs = form.querySelectorAll('input, select');
        inputs.forEach(input => {
            input.addEventListener('change', function() {
                // Optional: Add visual indicator that form has unsaved changes
                form.classList.add('border-warning');
            });
        });
    });
}); 