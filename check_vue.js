const jsdom = require("jsdom");
const { JSDOM } = jsdom;
const fs = require('fs');

const html = fs.readFileSync('static/index.html', 'utf8');

const virtualConsole = new jsdom.VirtualConsole();
virtualConsole.on("jsdomError", (error) => {
    console.error("JSDOM Error:", error.message);
});
virtualConsole.on("error", (error) => {
    console.error("Console Error:", error);
});

const dom = new JSDOM(html, {
    runScripts: "dangerously",
    virtualConsole
});

setTimeout(() => {
    console.log("Check complete.");
    process.exit(0);
}, 2000);
