
document.addEventListener("DOMContentLoaded", function () {

    // Booking form
    const targetType = document.getElementById("targetType");
    const roomSelect = document.getElementById("roomSelect");
    const resourceSelect = document.getElementById("resourceSelect");

    if (targetType) {
        function toggleBookingFields() {
            const isRoom = targetType.value === "Room";
            roomSelect.style.display = isRoom ? "block" : "none";
            resourceSelect.style.display = isRoom ? "none" : "block";

            roomSelect.querySelector("select").required = isRoom;
            resourceSelect.querySelector("select").required = !isRoom;
        }

        targetType.addEventListener("change", toggleBookingFields);
        toggleBookingFields();
    }

    // Maintenance form
    const maintenanceType = document.getElementById("maintenanceType");
    const maintenanceRoom = document.getElementById("maintenanceRoom");
    const maintenanceResource = document.getElementById("maintenanceResource");

    if (maintenanceType) {
        function toggleMaintenanceFields() {
            const isRoom = maintenanceType.value === "Room";
            maintenanceRoom.style.display = isRoom ? "block" : "none";
            maintenanceResource.style.display = isRoom ? "none" : "block";

            maintenanceRoom.querySelector("select").required = isRoom;
            maintenanceResource.querySelector("select").required = !isRoom;
        }

        maintenanceType.addEventListener("change", toggleMaintenanceFields);
        toggleMaintenanceFields();
    }
});
