// Evaluate in the reference viewport. Only layout metadata leaves the page.
(() => {
  const blocks = []
  const ids = new Map()
  const edges = css => ["Top","Right","Bottom","Left"].map(side => [
    css["border"+side+"Width"],css["border"+side+"Style"],css["border"+side+"Color"]
  ])
  const decoration = css => ({
    borders: edges(css), radius: css.borderRadius, shadow: css.boxShadow,
    transform: css.transform, background: css.backgroundColor, padding: css.padding,
    backgroundImage: css.backgroundImage !== "none", clip: css.overflow
  })
  let truncated = false
  for (const el of document.querySelectorAll("header,nav,main,aside,footer,article,section,div,span,time,small,li,ul,ol,h1,h2,h3,h4,h5,h6,p,img,video,iframe,form,button,figure,a,details,summary,dialog,[role=tooltip],[role=dialog],[aria-expanded]")) {
    const footer = el.closest("footer,[role=contentinfo]")
    if (blocks.length >= 1200 || (blocks.length >= 1000 && !footer)) { truncated = true; continue }
    const rect = el.getBoundingClientRect()
    if (rect.width < 8 || rect.height < 8 || rect.right <= 0 || rect.left >= innerWidth) continue
    const css = getComputedStyle(el)
    if (css.visibility === "hidden" || css.opacity === "0") continue
    const tag = el.localName
    const tokens = (el.id + " " + el.className).toLowerCase()
    const role = /\b(ad|ads|advertisement|sponsor|adslot)\b/.test(tokens) ? "ad"
      : tag === "video" || /\b(video|player)\b/.test(tokens) ? "video"
      : el.querySelectorAll(":scope > article").length >= 2 ? "stories"
      : tag === "iframe" ? "embed" : tag
    const region = footer ? "footer" : el.closest("header,[role=banner]") ? "header"
      : el.closest("aside,[role=complementary]") ? "aside" : "body"
    const pseudo = {}
    for (const side of ["before","after"]) {
      const part = getComputedStyle(el, "::"+side)
      if (!["none","normal"].includes(part.content) && part.display !== "none")
        pseudo[side] = {...decoration(part), width:part.width,height:part.height,position:part.position}
    }
    let parent = el.parentElement
    while (parent && !ids.has(parent)) parent = parent.parentElement
    const id = blocks.length
    ids.set(el, id)
    blocks.push({
      interaction: {
        role: el.getAttribute("role"), expanded: el.getAttribute("aria-expanded"),
        popup: el.getAttribute("aria-haspopup"), hasTitle: el.hasAttribute("title"),
        focused: el === document.activeElement, hovered: el.matches(":hover"),
        open: el.matches("dialog[open],details[open]"), cursor:css.cursor,
        transition: [css.transitionProperty,css.transitionDuration,css.transitionDelay,css.transitionTimingFunction],
        animation: [css.animationName,css.animationDuration,css.animationDelay,css.animationTimingFunction],
        transform: css.transform, opacity:css.opacity, scrollSnap:css.scrollSnapType,
        activeMotion: el.getAnimations().slice(0,4).map(a => ({
          duration:a.effect?.getTiming().duration,
          frames:a.effect?.getKeyframes().slice(0,6).map(({opacity, transform, translate, scale, offset})=>({opacity,transform,translate,scale,offset}))
        }))
      },
      region, tag, pseudo, ...decoration(css),
      insets: [Math.round(rect.left),Math.round(innerWidth-rect.right)],
      margin: css.margin, maxWidth:css.maxWidth, boxSizing:css.boxSizing,
      position:css.position,top:css.top,wrap:css.flexWrap,objectPosition:css.objectPosition,
      aspectRatio:css.aspectRatio, font:css.fontFamily,line:css.lineHeight,
      letterSpacing:css.letterSpacing,underline:css.textDecorationLine,
      id, parent: ids.get(parent) ?? null, role,
      ...(role === "ad" ? {
        shape: rect.width < .9 * rect.height ? "portrait" : rect.width > 1.1 * rect.height ? "landscape" : "square",
        siblingIndex: Array.from(el.parentElement.children).indexOf(el)
      } : {}),
      box: [rect.x + scrollX, rect.y + scrollY, rect.width, rect.height].map(Math.round),
      display: css.display, tracks: css.gridTemplateColumns, gap: css.gap,
      direction: css.flexDirection, order: css.order,
      align: css.textAlign, size: css.fontSize, weight: css.fontWeight,
      color: css.color, fit: css.objectFit
    })
  }
  const flags = { email:false, home:false, signup:false }
  for (const f of document.querySelectorAll("footer,[role=contentinfo]")) {
    const visible = selector => [...f.querySelectorAll(selector)].filter(n=>n.getClientRects().length && getComputedStyle(n).visibility !== "hidden")
    flags.email ||= !!visible('a[href^="mailto:"]').length
    flags.signup ||= !!visible('form input[type=email]').length
    flags.home ||= visible("a").some(a=>a.origin===location.origin && a.pathname==="/" && /^home$/i.test(a.textContent.trim()))
  }
  return { width: innerWidth, height: innerHeight, overflow: Math.max(0,document.documentElement.scrollWidth-innerWidth),
    footer: flags, truncated, blocks }
})()
