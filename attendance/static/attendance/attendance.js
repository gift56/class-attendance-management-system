document.addEventListener("DOMContentLoaded", function () {
    const controls = document.querySelector("[data-attendance-controls]");
    if (!controls) {
        return;
    }

    const rows = Array.from(document.querySelectorAll("[data-attendance-row]"));
    const selectAll = controls.querySelector("[data-select-all]");

    function setRowStatus(row, status) {
        const statusField = row.querySelector('select[name$="-status"]');
        if (statusField) {
            statusField.value = status;
            statusField.dispatchEvent(new Event("change", { bubbles: true }));
        }
    }

    controls.querySelectorAll("[data-mark-selected]").forEach(function (button) {
        button.addEventListener("click", function () {
            const status = button.dataset.markSelected;
            rows.forEach(function (row) {
                if (row.querySelector(".attendance-row-select").checked) {
                    setRowStatus(row, status);
                }
            });
        });
    });

    controls.querySelectorAll("[data-mark-all]").forEach(function (button) {
        button.addEventListener("click", function () {
            rows.forEach(function (row) {
                setRowStatus(row, button.dataset.markAll);
            });
        });
    });

    selectAll.addEventListener("change", function () {
        rows.forEach(function (row) {
            row.querySelector(".attendance-row-select").checked = selectAll.checked;
        });
    });

    rows.forEach(function (row) {
        row.querySelector(".attendance-row-select").addEventListener(
            "change",
            function () {
                selectAll.checked = rows.every(function (attendanceRow) {
                    return attendanceRow.querySelector(".attendance-row-select").checked;
                });
            }
        );
    });
});
