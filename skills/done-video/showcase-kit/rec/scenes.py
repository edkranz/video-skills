def load(g,path="/"):
    g.goto(U+path,wait_until="load"); g.wait_for_timeout(500)
    for _ in range(12): g.clock.run_for(100); g.wait_for_timeout(12)
    g.evaluate("()=>document.getAnimations().forEach(a=>{try{a.finish()}catch{}})")
def at(sc,w,n=0): return [x["start"] for x in TL[sc]["words"] if x["w"].lower().strip(".,!?").startswith(w)][n]-TL[sc]["start"]
def dur(sc): return TL[sc]["end"]-TL[sc]["start"]
DASH="/should-ai-review-our-code-first/"
def dash(r,g):
    load(g,DASH); r.pos=(640,560)
    nav=lambda x:(lambda:g.locator("aside .ds-navitem:visible",has_text=x).first)
    for w,x in(("where","Where the team is at"),("what","In their own words"),("the","Hot takes")):
        t=[y["start"]-TL["dash"]["start"] for y in TL["dash"]["words"] if y["w"].lower().startswith(w)][-1]
        r.move(t-.62,t-.1,nav(x),(.62,.5)); r.click(t)
    r.move(at("dash","hot")+.35,at("dash","hot")+1.1,lambda:(700,600))
    return 0,dur("dash")
def portal(r,g):
    load(g,"/auth/signed-out"); r.pos=(700,560); c=round((at("portal","account")+.1)*4)/4
    r.move(at("portal","sign")-.1,c-.25,lambda:g.get_by_text("Sign in with")); r.click(c,U+"/")
    r.move(c+.5,c+1.1,lambda:(760,470)); r.scroll(at("portal","every"),at("portal","there")+.3,"html",560)
    return 0,dur("portal")
def people(r,g):
    load(g,"/people"); r.pos=(620,120); c=1.0
    r.move(.1,c-.12,lambda:g.locator("a.person-card.you"),(.5,.5)); r.click(c,"**/people/alex-smith")
    def tw(): r.dy=g.evaluate("document.querySelector('#twins').getBoundingClientRect().top+scrollY")
    r.move(c+.45,c+1.0,lambda:(860,330))
    r.scroll(1.9,2.6,"html",245)
    y=at("people","can"); r.scroll(y,at("people","opinion"),"html",TWIN-245)
    r.rect("twin",at("people","twin")+.1,lambda:g.locator("#twins a.twin").first); r.rect("answers",2.8,lambda:g.locator(".week-answers").first)
    return 0,dur("people")
def insights(r,g):
    load(g,"/"); r.pos=(700,300); c=1.0
    r.move(.1,c-.12,lambda:g.locator("nav.sections a",has_text="Insights")); r.click(c,"**/insights")
    r.move(c+.5,c+1.2,lambda:(620,330)); r.scroll(at("insights","see")-.25,at("insights","see")+.4,"html",70)
    r.rect("hugo",at("insights","against"),lambda:g.locator("#contrarians .rank-head").first); r.rect("hugotext",at("insights","against"),lambda:g.locator("#contrarians .rank p.small").first)
    b=at("insights","and")
    r.move(b-.65,b-.1,lambda:g.locator("nav.subnav a",has_text="Topic gaps")); r.click(b)
    r.move(b+.5,b+1.1,lambda:(700,560))
    r.rect("gap",at("insights","bringing"),lambda:g.locator("#gaps .rank-head").first)
    return 0,dur("insights")
TWIN=740
SCENES=dict(dash=dash,portal=portal,people=people,insights=insights)
