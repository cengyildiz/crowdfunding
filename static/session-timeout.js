/* Oturum zaman aşımı uyarısı.
 *
 * Giriş yapılmışsa ve "Beni hatırla" seçilmemişse, oturumun kapanmasına
 * data-warning-seconds kala ekranda bir uyarı penceresi açılır.
 * Kalan süre sunucudan (/oturum/durum) öğrenilir; bu istek oturumu uzatmaz.
 * Böylece başka bir sekmede işlem yapılırsa bu sekme de bunu fark eder.
 */
(function () {
  var box = document.getElementById("session-warning");
  if (!box) return;

  var warningSeconds = parseInt(box.dataset.warningSeconds, 10) || 120;
  var statusUrl = box.dataset.statusUrl;
  var extendUrl = box.dataset.extendUrl;
  var logoutUrl = box.dataset.logoutUrl;
  var loginUrl = box.dataset.loginUrl;
  var csrfToken = box.dataset.csrf;
  var countdown = document.getElementById("session-warning-countdown");
  var continueButton = document.getElementById("session-warning-continue");
  var checkTimer = null;
  var tickTimer = null;
  var deadline = 0;

  function formatTime(seconds) {
    var m = Math.floor(seconds / 60);
    var s = seconds % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function hideWarning() {
    box.hidden = true;
    clearInterval(tickTimer);
  }

  function sessionEnded() {
    hideWarning();
    // Sayfa yenilenince sunucu oturumu kapatır ve giriş sayfasında mesaj gösterir.
    window.location.href = loginUrl;
  }

  function showWarning(secondsLeft) {
    deadline = Date.now() + secondsLeft * 1000;
    box.hidden = false;
    continueButton.focus();
    clearInterval(tickTimer);
    function tick() {
      var left = Math.max(0, Math.round((deadline - Date.now()) / 1000));
      countdown.textContent = formatTime(left);
      if (left <= 0) {
        clearInterval(tickTimer);
        // Süre bitti; başka sekmede uzatılmış olabilir, sunucuya son kez sor.
        check();
      }
    }
    tick();
    tickTimer = setInterval(tick, 1000);
  }

  function schedule(secondsLeft) {
    clearTimeout(checkTimer);
    var wait = secondsLeft - warningSeconds;
    if (wait <= 0) {
      // Uyarı açıkken başka sekmede uzatılıp uzatılmadığına 15 saniyede bir bakılır;
      // süre bitince geri sayım zaten sunucuya bir kez daha sorar.
      wait = Math.min(15, secondsLeft);
    }
    wait = Math.max(1, wait);
    checkTimer = setTimeout(check, wait * 1000);
  }

  function handle(data) {
    if (!data.logged_in) {
      sessionEnded();
    } else if (data.seconds_left === null) {
      hideWarning(); // "Beni hatırla" oturumu
    } else if (data.seconds_left <= 0) {
      sessionEnded();
    } else if (data.seconds_left <= warningSeconds) {
      showWarning(data.seconds_left);
      schedule(data.seconds_left); // süre bitmeden başka sekmede uzatılırsa fark edilsin
    } else {
      hideWarning();
      schedule(data.seconds_left);
    }
  }

  function check() {
    fetch(statusUrl, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(handle)
      .catch(function () { schedule(warningSeconds + 30); });
  }

  continueButton.addEventListener("click", function () {
    fetch(extendUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRFToken": csrfToken, Accept: "application/json" },
    })
      .then(function (r) { return r.json(); })
      .then(handle)
      .catch(sessionEnded);
  });

  document.getElementById("session-warning-logout").addEventListener("click", function () {
    window.location.href = logoutUrl;
  });

  schedule(parseInt(box.dataset.secondsLeft, 10));
})();
