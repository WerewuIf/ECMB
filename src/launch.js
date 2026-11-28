"use strict";

// Retains the launch countdown from the supplied standalone HTML.
// The global main() function is provided by the TeaVM engine in classes.js.
(function () {
    var launchInterval = -1;
    var launchCounter = 1;
    var launchCountdownNumberElement = null;
    var launchCountdownProgressElement = null;
    var launchSkipCountdown = false;

    function launchTick() {
        launchCountdownNumberElement.innerText = String(Math.floor(6.0 - launchCounter * 0.06));
        launchCountdownProgressElement.style.width = String(launchCounter) + "%";

        if (++launchCounter > 100 || launchSkipCountdown) {
            clearInterval(launchInterval);
            setTimeout(function () {
                var overlay = document.getElementById("launch_countdown_screen");
                if (overlay && overlay.parentNode) {
                    overlay.parentNode.removeChild(overlay);
                }
                document.body.style.backgroundColor = "black";

                if (typeof main !== "function") {
                    console.error("Eaglercraft engine did not expose main(); check script order.");
                    return;
                }
                main();
            }, 50);
        }
    }

    window.addEventListener("load", function () {
        launchCountdownNumberElement = document.getElementById("launchCountdownNumber");
        launchCountdownProgressElement = document.getElementById("launchCountdownProgress");
        var skipButton = document.getElementById("skipCountdown");
        var bootButton = document.getElementById("bootMenu");

        if (!launchCountdownNumberElement || !launchCountdownProgressElement) {
            // Defensive fallback if the launch overlay was removed from the XHTML.
            if (typeof main === "function") main();
            else console.error("Eaglercraft launch overlay is missing and main() is unavailable.");
            return;
        }

        launchInterval = setInterval(launchTick, 50);

        if (skipButton) {
            skipButton.addEventListener("click", function () {
                launchSkipCountdown = true;
            });
        }
        if (bootButton) {
            bootButton.addEventListener("click", function () {
                launchSkipCountdown = true;
                window.eaglercraftXOpts.showBootMenuOnLaunch = true;
            });
        }
    });
})();
