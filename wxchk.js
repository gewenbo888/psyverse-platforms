const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const sp = await createTaskSpace("r1021");
  const p = await sp.newPage();
  await p.goto("https://wxw.moe/", {waitUntil:'networkidle', timeout:20000}).catch(()=>{});
  await sleep(7000);
  const r = await p.evaluate(() => ({
    path: location.pathname,
    hasComposer: !!document.querySelector('.compose-form, .drawer__inner, .compose-form__publish'),
    hasHome: /本站时间线|本地时间线|联邦时间线|Home|Local|Federated/.test(document.body.innerText),
    txt: document.body.innerText.replace(/\n+/g,' | ').slice(0,250)
  }));
  console.log("WXW:", JSON.stringify(r, null, 1));
})();
