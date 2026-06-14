document.addEventListener('DOMContentLoaded', () => {
    // ==========================================================================
    // Modal Selectors & Functions
    // ==========================================================================
    const addModal = document.getElementById('addModal');
    const editModal = document.getElementById('editModal');
    const deleteModal = document.getElementById('deleteModal');

    const openAddModalBtn = document.getElementById('openAddModalBtn');

    function openModal(modal) {
        if (modal) {
            modal.classList.add('active');
            document.body.style.overflow = 'hidden'; // Prevent background scrolling
        }
    }

    function closeModal(modal) {
        if (modal) {
            modal.classList.remove('active');
            document.body.style.overflow = ''; // Restore scrolling
        }
    }

    // Attach listeners to close modals when close/cancel is clicked
    document.querySelectorAll('.modal-overlay').forEach(modal => {
        // Close on X button
        const closeBtn = modal.querySelector('.modal-close-btn');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => closeModal(modal));
        }

        // Close on Cancel button
        const cancelBtn = modal.querySelector('.modal-cancel-btn');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => closeModal(modal));
        }

        // Close on clicking the backdrop itself
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal(modal);
            }
        });
    });

    // Esc Key Listener to close active modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const activeModal = document.querySelector('.modal-overlay.active');
            if (activeModal) {
                closeModal(activeModal);
            }
        }
    });

    // Open Add Modal
    if (openAddModalBtn) {
        openAddModalBtn.addEventListener('click', () => openModal(addModal));
    }

    // ==========================================================================
    // Edit Application Setup
    // ==========================================================================
    const editForm = document.getElementById('editForm');
    const editCompanyName = document.getElementById('edit_company_name');
    const editJobRole = document.getElementById('edit_job_role');
    const editDateApplied = document.getElementById('edit_date_applied');
    const editStatus = document.getElementById('edit_status');
    const editNotes = document.getElementById('edit_notes');

    document.querySelectorAll('.edit-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.getAttribute('data-id');
            const company = btn.getAttribute('data-company');
            const role = btn.getAttribute('data-role');
            const date = btn.getAttribute('data-date');
            const status = btn.getAttribute('data-status');
            const notes = btn.getAttribute('data-notes');

            // Populate form values
            editCompanyName.value = company;
            editJobRole.value = role;
            editDateApplied.value = date;
            editStatus.value = status;
            editNotes.value = notes;

            // Set Form action dynamically to "/edit/<id>/"
            editForm.action = `/edit/${id}/`;

            openModal(editModal);
        });
    });

    // ==========================================================================
    // Delete Application Setup
    // ==========================================================================
    const deleteForm = document.getElementById('deleteForm');
    const deleteJobText = document.getElementById('deleteJobText');

    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.getAttribute('data-id');
            const company = btn.getAttribute('data-company');
            const role = btn.getAttribute('data-role');

            // Set confirmation text
            deleteJobText.textContent = `${role} at ${company}`;

            // Set Form action dynamically to "/delete/<id>/"
            deleteForm.action = `/delete/${id}/`;

            openModal(deleteModal);
        });
    });

    // ==========================================================================
    // Click Stat Cards to Filter
    // ==========================================================================
    const statCards = document.querySelectorAll('.stat-card');
    statCards.forEach(card => {
        card.addEventListener('click', () => {
            const statusFilter = card.getAttribute('data-status-filter');
            const selectStatus = document.querySelector('select[name="status"]');
            
            if (selectStatus) {
                // If it is already selected, click clears the filter, otherwise select it
                if (selectStatus.value === statusFilter && statusFilter !== "") {
                    selectStatus.value = "";
                } else {
                    selectStatus.value = statusFilter;
                }
                
                // Submit the form automatically
                selectStatus.form.submit();
            }
        });
    });

    // ==========================================================================
    // Auto-dismiss Alerts after 5 seconds
    // ==========================================================================
    document.querySelectorAll('.alert').forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                alert.remove();
            }, 500);
        }, 5000);
    });
});
