const helpDialog = document.getElementById("dashboard-help");
document.querySelector('[aria-controls="dashboard-help"]').addEventListener("click", () => {
  helpDialog.showModal();
});
