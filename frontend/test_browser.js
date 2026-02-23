const puppeteer = require('puppeteer');

(async () => {
    const browser = await puppeteer.launch();
    const page = await browser.newPage();

    page.on('console', msg => console.log('PAGE LOG:', msg.text()));
    page.on('pageerror', error => console.log('PAGE ERROR:', error.message));
    page.on('response', response => console.log('RESPONSE:', response.status(), response.url()));
    page.on('requestfailed', request => console.log('REQUEST FAILED:', request.url(), request.failure().errorText));

    await page.goto('file://c:/Users/L.Maheshwara reddy/OneDrive/Documents/Desktop/ThreatPulse/threatpulse/frontend/scan_file.html');

    // Select a file to upload
    const inputUploadHandle = await page.$('input[type="file"]');
    await inputUploadHandle.uploadFile('c:/Users/L.Maheshwara reddy/OneDrive/Documents/Desktop/ThreatPulse/threatpulse/README.md');

    // Wait for network idle or error
    await new Promise(r => setTimeout(r, 3000));

    await browser.close();
})();
