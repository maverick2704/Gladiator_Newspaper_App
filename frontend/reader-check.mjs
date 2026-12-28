import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {chromium} from 'playwright-core'
import {preview} from 'vite'

// Use the project's real preview proxy with an isolated test API and dynamic ports.
const password = readFileSync(0, 'utf8')
const target = 'http://127.0.0.1:' + Number(process.argv[2])
const server = await preview({
  preview: {host:'127.0.0.1', port:0, proxy:{'/api':{target}}},
})
const origin = 'http://127.0.0.1:' + server.httpServer.address().port
let browser
try {
  browser = await chromium.launch(process.env.CHROME_PATH ?
    {executablePath:process.env.CHROME_PATH} : {channel:'chrome'})
  const page = await browser.newPage({viewport:{width:1300,height:900}})
  page.setDefaultTimeout(10000)
  const errors = []
  page.on('pageerror', error=>errors.push(error.message))
  const click = name=>page.getByRole('button',{name,exact:true}).click()
  const front = ()=>page.waitForSelector('.front')
  const closeGuide = ()=>page.click('.readerTools .close')
  async function sources(edition, query) {
    await page.click('.readerGuide')
    await click('Sources')
    await page.selectOption('.find select',edition)
    await page.fill('.find input',query)
    await page.locator('.catalog button:enabled').first().click()
    await page.waitForSelector('.sourceDialog dl')
  }

  await page.route('**/api/auth/me', route=>route.fulfill({status:503}), {times:1})
  await page.goto(origin+'/login')
  await click('Try again')
  await page.waitForSelector('#username')
  const accounts = {
    scrum_user:'scrum-master', agile_quickledger:'agile-team', pm_user:'product-manager',
    devops_user:'devops', cxo_user:'cxo',
  }
  for (const [user,role] of Object.entries(accounts)) {
    await page.fill('#username',user)
    await page.fill('#password',password)
    await page.click('.primary')
    await front()
    const home = origin+'/newspaper/'+role
    assert.equal(page.url(),home)
    await page.reload()
    await front()
    if (role==='scrum-master') {
      await page.click('button.team')
      await page.fill('.menu input','QuickLedger')
      await page.click('.choices button')
      await page.waitForURL(home+'?team=quickledger')
      await front()
      assert.match(await page.innerText('button.team'), /QuickLedger/)
      await page.goto(home+'?as_of=2027-03-01')
      await front()
      assert.match(await page.innerText('.front h1'), /No data for this period/)
      for (const [params,error] of [['as_of=9999-12-31',/valid edition date/],['team=unknown',/Unknown team/]]) {
        await page.goto(home+'?'+params)
        assert.match(await page.innerText('main [role=alert]'),error)
        await page.click('main [role=alert] a')
        await front()
      }
    }
    if (role==='agile-team') {
      assert.equal(await page.locator('button.team').count(),0)
      assert.match(await page.locator('aside').last().innerText(), /Incomplete/)
      await page.goto(origin+'/newspaper/cxo')
      await page.waitForURL(origin+'/403')
      await page.click('main a')
      await front()
    }
    if (role==='devops') {
      for (const [edition,total] of [['Past',25],['Current',11]]) {
        await sources(edition,'PRs merged')
        assert.equal(await page.locator('.sourceDialog option').count(),total)
        await page.click('.sourceDialog .close')
        await closeGuide()
      }
    }
    if (role==='cxo') {
      await page.click('.comparison>summary')
      await page.fill('.comparison input','QuickLedger')
      assert.match(await page.innerText('.comparison tbody'), /6\/6 sources/i)
    }
    await page.click('.readerGuide')
    await click('Data status')
    await page.locator('.dataset summary').first().click()
    await closeGuide()
    await sources('Past','completed')
    await page.fill('.sourceFind','source row')
    await page.waitForSelector('.sourceDialog dd')
    await page.click('.sourceDialog .close')
    await click('Attention')
    if (await page.locator('.catalog button:enabled').count()) {
      await page.locator('.catalog button:enabled').first().click()
      await page.waitForSelector('.sourceDialog dl')
      await page.click('.sourceDialog .close')
    }
    await closeGuide()
    await page.click('button.download')
    await page.frameLocator('iframe').locator('h1').waitFor()
    const [download] = await Promise.all([page.waitForEvent('download'),page.click('a.download')])
    const html = readFileSync(await download.path(),'utf8')
    const previewText = await page.evaluate(async()=> (await fetch(document.querySelector('iframe').src)).text())
    assert.ok(html===previewText,'Downloaded edition differs from preview')
    if (role==='agile-team') assert.ok(html.includes('quickledger') && !html.includes('mosaichub'))
    await page.setViewportSize({width:375,height:800})
    for (const cls of ['publication','readerTools']) {
      if (cls==='readerTools') {
        await page.click('.readerGuide')
        await click('Sources')
      }
      assert.ok(await page.locator('.'+cls).evaluate(el=>el.scrollWidth<=el.clientWidth),cls)
      assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),'Page overflow')
      await page.click('.'+cls+' .close')
    }
    await click('Log out')
    await page.waitForSelector('#username')
    await page.setViewportSize({width:1300,height:900})
    console.log(role,'passed')
  }
  assert.deepEqual(errors,[])
} finally {
  await browser?.close()
  await server.close()
}
