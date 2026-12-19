for (const input of document.querySelectorAll('.auth-form input[type="password"]')) {
    const wrapper = document.createElement('div');
    wrapper.className = 'password-field';
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-controls', input.id);
    const label = input.labels[0].textContent.replace(/:$/, '').toLowerCase();

    function setVisible(visible) {
        input.type = visible ? 'text' : 'password';
        button.textContent = visible ? 'Hide' : 'Show';
        button.setAttribute('aria-label', button.textContent + ' ' + label);
    }

    setVisible(false);
    button.addEventListener('click', () => setVisible(input.type === 'password'));
    input.before(wrapper);
    wrapper.append(input, button);
}
