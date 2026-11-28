"use strict";

// This configuration must run before the TeaVM engine (classes.js).
window.eaglercraftXOpts = {
    container: "game_frame",
    assetsURI: "js/assets.epk",
    worldsDB: "worlds",
    relays: [
        {
            addr: "wss://relay.eaglercraft.net/",
            comment: "Eaglercraft Shared World Relay",
            primary: true
        }
    ]
};
