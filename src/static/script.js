document.getElementById('emailForm').addEventListener('submit', function() {
    const btn = document.getElementById('submitBtn');
    const btnText = btn.querySelector('.btn-text');
    const btnLoader = btn.querySelector('.btn-loader');
    
    btnText.classList.add('d-none');
    btnLoader.classList.remove('d-none');
    btn.disabled = true; // Desabilita o botão para evitar múltiplos submits
});
