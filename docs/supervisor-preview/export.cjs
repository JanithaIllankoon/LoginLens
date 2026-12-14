const fs=require('node:fs')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
const {chromium}=require('playwright')
const base=__dirname
const output=path.resolve(process.argv[2]||'LoginLens - Supervisor pack')
const screens=path.join(output,'Screens')
const brand=path.join(base,'../../branding')
const read=file=>fs.readFileSync(path.join(base,file),'utf8')
const uri=file=>'data:image/svg+xml;base64,'+fs.readFileSync(path.join(brand,file)).toString('base64')
const standalone=read('index.html')
  .replace('<link rel="stylesheet" href="screens.css">',()=>'<style>'+read('screens.css')+'</style>')
  .replace('<script src="screens.js"></script>',()=>'<script>'+read('screens.js')+'</script>')
  .replace('../../branding/loginlens-logo-dark.svg',uri('loginlens-logo-dark.svg'))
  .replace('../../branding/loginlens-app-icon.svg',uri('loginlens-app-icon.svg'))
fs.mkdirSync(screens,{recursive:true})
const target=path.join(output,'LoginLens.html')
fs.writeFileSync(target,standalone)
const states=[
  ['queue','01-Alert-queue'],
  ['case-1048','02-Alert-investigation'],
  ['case-1044','03-Shared-office-low'],
  ['case-1045','04-Mixed-history-medium'],
  ['history','05-Login-history'],
  ['admin','06-Admin-sign-in'],
  ['denied','07-Access-denied'],
  ['employee','08-Employee-sign-in'],
  ['register','09-Registration'],
  ['home','10-Employee-home'],
  ['limited','11-Rate-limited'],
  ['stale','12-Alert-changed'],
  ['case-1047','13-Escalated-alert'],
  ['case-1046','14-Repeated-failures']
]
async function exportScreens(){
  const browser=await chromium.launch({executablePath:process.env.LOGINLENS_CHROMIUM||undefined,headless:true})
  try{
    const p=await browser.newPage({viewport:{width:1536,height:1024},deviceScaleFactor:2,locale:'en-GB'})
    const go=async route=>{
      await p.goto(pathToFileURL(target).href+'#'+route)
      await p.waitForSelector('h1',{timeout:3000})
      await p.evaluate(()=>document.fonts.ready)
    }
    async function capture(file){
      await p.setViewportSize({width:1536,height:1024})
      const height=await p.evaluate(()=>Math.max(1024,document.body.scrollHeight))
      await p.setViewportSize({width:1536,height})
      await p.screenshot({path:path.join(screens,file+'.png'),fullPage:true})
    }
    for(const [route,file] of states){
      await go(route)
      await capture(file)
    }
    await go('case-1048')
    await p.click('[data-decision="Reviewed"]')
    await p.fill('textarea','The successful sign-in came from a different source than the last two logins. I requested confirmation from the account owner.')
    await capture('15-Review-form')
    await p.click('#review .action')
    await p.waitForSelector('.notice')
    await capture('16-Decision-saved')
    await go('queue')
    await p.click('[data-open="1048"]')
    await p.waitForSelector('.review dl')
    await capture('17-Reopened-review')
  }finally{
    await browser.close()
  }
}
exportScreens().catch(error=>{console.error(error);process.exitCode=1})
