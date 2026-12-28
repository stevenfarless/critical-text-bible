// Treveris-inspired proof stylesheet for The Critical Text Bible with
// Integrated and Footnoted Variants.
// All measures are in millimetres / points at the top of this file so that a
// style tweak is one edit plus one rebuild.
#import "droplet/lib.typ": dropcap

#let edition-title = "The Critical Text Bible with Integrated and Footnoted Variants"

// ---------- Inks, type and page geometry ----------
// Color roles:
//   ink           #000000  body text, footnotes, headings.
//   red           #A6192E  chapter and verse numbers, running heads, links,
//                          rules and display headings.
//   bracket-gray  #333333  restored verses and the major bracketed passages;
//                          darker than caption-gray so brackets read as text.
//   caption-gray  #7a7a7a  manuscript notices, title-page captions and other
//                          secondary explanatory text.  A darker #707070 is a
//                          candidate only after a printed-proof comparison.
//   paper         #ffffff  page and reversed-out drop-cap lettering.
#let ink = rgb("#000000")
#let red = rgb("#A6192E")
#let caption-gray = rgb("#7a7a7a")
#let bracket-gray = rgb("#333333")
#let paper = rgb("#ffffff")
#let font-body = "Gentium Book Plus"
#let font-head = "EB Garamond"
#let font-drop = "UnifrakturCook"
#let font-hebrew = "Frank Ruhl Libre"

#let page-w = 140mm
#let page-h = 216mm
#let margin-inside = 19mm
#let margin-outside = 21mm
#let margin-top = 18mm
#let margin-bottom = 17mm
#let measure-w = 100mm

#let body-size = 10pt
#let body-leading = 6.5pt          // line box 6.5 pt + leading = 13 pt baselines
#let para-indent = 5mm
#let verse-size = 7pt
#let chapter-size = 16pt
#let note-size = 7.5pt
#let note-leading = 4.625pt       // 7.5 pt on 9.5 pt baselines
#let heading1-size = 9.5pt
#let heading2-size = 9pt
#let refs-size = 7.5pt
#let poem-indent = 3.5mm
#let block-indent = 6mm
#let list-indent = 5mm
#let stanza-extra = 6.5pt
#let half-line = 6.5pt

// Margin-number columns, measured leftwards from the left edge of the text block.
// Verse and chapter numbers share the same right edge, as in the Treveris sampler.
#let vn-right = 3mm
#let vn-width = 6mm
#let chap-right = 3mm
#let chap-width = 7mm

// 3 lines at 13 pt baseline rhythm = 32.5 pt from the top of line 1 to the
// baseline of line 3.  Keep the flow height at three lines so text returns to
// the full measure below the initial.
#let dc-height = 31pt
#let dc-gap = 2.1mm

// ---------- Small helpers ----------
#let chapter-range(nums) = {
  let parts = ()
  let i = 0
  while i < nums.len() {
    let j = i
    while j + 1 < nums.len() and nums.at(j + 1) == nums.at(j) + 1 { j += 1 }
    if j == i { parts.push(str(nums.at(i))) } else {
      parts.push(str(nums.at(i)) + "–" + str(nums.at(j)))
    }
    i = j + 1
  }
  parts.join(", ")
}

// An empty metadata anchor holds a stable PDF link target for a label.
#let anchor(id) = metadata((anchor: id))

// Running heads follow the Treveris sampler: a small neutral caption at top
// centre, the book with its chapter range at the outer corner, and the current
// section heading in italic at the inner corner.  Facing pages mirror them.
#let running-head(running-title, page-offset: 0) = context {
  let pg = counter(page).get().first()
  let phys = pg - page-offset
  let metas = query(metadata).filter(m => type(m.value) == dictionary)
  // Book opening pages carry the title alone, with no running head.
  if phys == 1 { return none }
  if metas.any(m => m.value.at("opening", default: false) and m.location().page() == phys) { return none }
  // Front-matter continuation pages get a small outer-corner label.
  let contents = metas.filter(m => m.value.at("contents", default: false))
  let about = metas.filter(m => m.value.at("about", default: false))
  let testament = metas.filter(m => m.value.at("testament", default: false))
  let body = metas.filter(m => m.value.at("body", default: false))
  let contents-pg = if contents.len() > 0 { contents.first().location().page() } else { 999999 }
  let about-pg = if about.len() > 0 { about.first().location().page() } else { 999999 }
  let testament-pg = if testament.len() > 0 { testament.first().location().page() } else { 999999 }
  let body-pg = if body.len() > 0 { body.first().location().page() } else { 999999 }
  if contents.len() > 0 and phys >= contents-pg and phys < testament-pg and phys < body-pg {
    if phys > contents-pg {
      let recto = calc.odd(pg)
      return block(above: 0pt, below: 0pt, width: 100%, {
        set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
        align(if recto { right } else { left }, text(
          font: font-head,
          size: 8.5pt,
          fill: red,
          weight: "medium",
          tracking: 0.8pt,
          smallcaps("Contents"),
        ))
      })
    }
    return none
  }
  if about.len() > 0 and phys > about-pg and phys < contents-pg {
    let recto = calc.odd(pg)
    return block(above: 0pt, below: 0pt, width: 100%, {
      set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
      align(if recto { right } else { left }, text(
        font: font-head,
        size: 8.5pt,
        fill: red,
        weight: "medium",
        tracking: 0.8pt,
        smallcaps("About This Edition"),
      ))
    })
  }
  if testament.len() > 0 and phys >= testament-pg and phys < body-pg { return none }
  let recto = calc.odd(pg)
  // Multi-book documents tag chapter metadata with a book and book index.
  // Then the running head follows the current book and counts its chapters.
  let bookmetas = metas.filter(m => "book" in m.value and m.value.at("book", default: "") != "")
  let multi = bookmetas.len() > 0
  let seen = ()
  let outer-title = running-title
  let active-idx = none
  if multi {
    let mine = bookmetas.filter(m => m.location().page() <= phys)
    if mine.len() == 0 { return none }
    let active = mine.at(-1)
    outer-title = active.value.book
    active-idx = active.value.bookidx
    for m in bookmetas {
      if m.value.bookidx == active-idx and "chapter" in m.value and m.location().page() <= phys and m.value.chapter not in seen {
        seen.push(m.value.chapter)
      }
    }
  } else {
    for m in metas {
      if "chapter" in m.value and m.location().page() <= phys and m.value.chapter not in seen {
        seen.push(m.value.chapter)
      }
    }
  }
  let range = chapter-range(seen)
  let outer = smallcaps[#outer-title#if range != "" [ #range]]
  // A section that starts right at the top of this page gives the running head,
  // even when the page did not start a new chapter.  Otherwise use the section
  // that was active when the page began.
  let top-band = margin-top + 60pt
  // Empty section markers come from chapter starts.  Ignore them so a chapter
  // that starts mid-page cannot blank the running head for the text above it.
  let on-page = metas
    .filter(m => "section" in m.value and m.value.section != "" and m.location().page() == phys)
    .filter(m => multi == false or m.value.at("bookidx", default: 0) == active-idx)
    .filter(m => locate(m.location()).position().y < top-band)
    .map(m => m.value.section)
  let prev-secs = metas
    .filter(m => "section" in m.value and m.value.section != "" and m.location().page() < phys)
    .filter(m => multi == false or m.value.at("bookidx", default: 0) == active-idx)
    .map(m => m.value.section)
  let sec = if on-page.len() > 0 { on-page.at(-1) } else if prev-secs.len() > 0 { prev-secs.at(-1) } else { "" }
  block(above: 0pt, below: 0pt, width: 100%, {
    set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
    // Give the section title all the width the short outer title leaves over,
    // so a long section title stays on one line.
    grid(
      columns: if recto { (1fr, auto) } else { (auto, 1fr) },
      column-gutter: 0pt,
      ..if recto {
        (
          align(left, text(font: font-head, size: 8.5pt, fill: red, style: "italic", hyphenate: false, sec)),
          align(right, text(font: font-head, size: 9pt, fill: red, weight: "medium", hyphenate: false, outer)),
        )
      } else {
        (
          align(left, text(font: font-head, size: 9pt, fill: red, weight: "medium", hyphenate: false, outer)),
          align(right, text(font: font-head, size: 8.5pt, fill: red, style: "italic", hyphenate: false, sec)),
        )
      },
    )
  })
}

// ---------- Document wrapper ----------
#let page-offset-state = state("page-offset", 0)
// Draft builds can ask vn() to place a tiny white guide dot at each verse
// start so the builder can measure which verses begin mid-line.
#let label-guide-state = state("label-guide", false)

#let treveris-book(running-title: "", pdf-title: "", author: edition-title, page-offset: 0, label-guide: false, body) = {
  page-offset-state.update(page-offset)
  label-guide-state.update(label-guide)
  set document(title: pdf-title, author: author)
  set page(
    width: page-w,
    height: page-h,
    margin: (inside: margin-inside, outside: margin-outside, top: margin-top, bottom: margin-bottom),
    binding: left,
    header: context running-head(running-title, page-offset: page-offset),
    header-ascent: 8mm,
    footer: context align(center, text(font: font-head, size: 8.5pt, fill: red, weight: "medium", features: ("onum",), str(counter(page).get().first()))),
    footer-descent: 7.5mm,
  )
  set text(
    font: font-body,
    size: body-size,
    fill: ink,
    lang: "en",
    region: "us",
    hyphenate: true,
    features: ("onum",),
  )
  set par(
    justify: true,
    linebreaks: "optimized",
    leading: body-leading,
    spacing: body-leading,
    first-line-indent: 0pt,
  )
  set footnote(numbering: "a")
  set footnote.entry(
    separator: line(length: 25mm, stroke: 0.4pt + red),
    clearance: 9pt,
    gap: 3pt,
    indent: 1.3em,
  )
  show footnote.entry: set text(size: note-size, fill: ink)
  show footnote.entry: set par(justify: true, leading: note-leading, spacing: 0pt, first-line-indent: 0pt)
  // Hidden headings feed the PDF bookmarks and reader outline.
  show heading: it => none
  body
}

// ---------- Chapter markers and margin numbers ----------
#let chapter-start(n, fresh: false, book: none, bookidx: 0) = {
  if book != none {
    metadata((chapter: n, section: "", newchapter: fresh, book: book, bookidx: bookidx))
  } else {
    metadata((chapter: n, section: "", newchapter: fresh))
  }
  counter(footnote).update(0)
}

// Verse and chapter numbers are anchored to the page, not to the local line,
// so they stay in the left margin beside drop caps, poetry and embedded blocks.
#let vn-text(n) = text(
  size: verse-size,
  fill: red,
  weight: "medium",
  features: ("onum",),
  top-edge: "cap-height",
  bottom-edge: "baseline",
  str(n),
)

#let chap-text(n) = text(
  size: chapter-size,
  fill: red,
  weight: "regular",
  features: ("onum",),
  top-edge: "cap-height",
  bottom-edge: "baseline",
  str(n),
)

// When two or more verses begin on the same line, each earlier number is
// nudged left by one slot so the group reads left to right (build_nt.py finds
// these groups from a draft layout and passes the slot count).
#let vn-shift = 3.4mm

// The tiny box keeps the marker on the line where the verse text starts.  A
// zero-width marker at a line break can be placed on the previous line, and
// here() then reports the previous line's x, which throws the margin label a
// full measure off the page.  Keeping the context inside the box makes
// here().position() read the box's final position; the negative space cancels
// the box so the text measure does not change.
#let vn(n, chap: none, nudge: 0) = {
  box(width: 0.01pt, height: 0.01pt, context {
    let pos = here().position()
    let pg = counter(page).get().first()
    // Inside/outside margins follow the physical page side.  Remove the
    // displayed-page offset so margin numbers stay on the correct edge.
    let phys = pg - page-offset-state.get()
    let text-left = if calc.odd(phys) { margin-inside } else { margin-outside }
    if chap != none {
      // The chapter number takes the margin slot where verse 1 would sit.
      // If a later verse starts on the same line, shift the chapter number
      // left by one slot per following label so the group reads in order.
      let dx = -vn-shift * nudge
      place(
        bottom + left,
        dx: text-left - pos.x - chap-right - chap-width + dx,
        box(width: chap-width, align(right, chap-text(chap))),
      )
    } else {
      if label-guide-state.get() {
        place(
          bottom + left,
          dx: 0pt,
          dy: 0pt,
          text(
            size: 1pt,
            fill: paper,
            top-edge: "baseline",
            bottom-edge: "baseline",
            ".",
          ),
        )
      }
      let dx = -vn-shift * nudge
      place(
        bottom + left,
        dx: text-left - pos.x - vn-right - vn-width + dx,
        box(width: vn-width, align(right, vn-text(n))),
      )
    }
  })
  h(-0.01pt)
  // Keep a zero-width verse marker with the word that follows it when the
  // line breaks just before the verse begins.
  if chap == none { text("\u{2060}") }
}

// A verse that begins partway through a line gets a small, zero-width raised
// red number directly before its first word instead of a margin number.  The
// number tucks into the preceding word space, so the measure and line breaks
// do not change, and the marker cannot read as part of the previous verse.
#let vn-inline(n) = {
  box(width: 0.01pt, height: 0.01pt, context {
    let t = text(
      size: 5.7pt,
      fill: red,
      weight: "medium",
      features: ("onum",),
      top-edge: "cap-height",
      bottom-edge: "baseline",
      str(n),
    )
    let w = measure(t).width
    place(
      bottom + left,
      dx: -w - 0.2pt,
      dy: -2.3pt,
      t,
    )
  })
  h(-0.01pt)
  text("\u{2060}")
}

// ---------- Inline helpers ----------
#let add(body) = emph(body)
#let wj(body) = body                  // switch: body => text(fill: red, body)
#let xref(body) = body
#let fqa(body) = emph(body)
#let noteref(body) = text(fill: red, weight: "medium", body)

// Missing-verse text: double brackets in a very dark gray, still easy to read.
#let bracketed(body) = text(fill: bracket-gray, body)
#let bracketopen() = text(fill: bracket-gray, "[[")
#let bracketclose() = text(fill: bracket-gray, "]]")

// ---------- Title and headings ----------
#let book-title(body, size: 25pt) = block(above: 0pt, below: 14pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(
    font: font-head,
    size: size,
    fill: red,
    weight: "medium",
    tracking: 0.5pt,
    smallcaps(body),
  ))
})

#let s1(body, meta: none) = block(above: 14pt, below: 3pt, width: 100%, sticky: true, {
  if meta != none { metadata(meta) }
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(font: font-head, size: heading1-size, fill: red, weight: "medium", smallcaps(body)))
})

#let s2(body) = block(above: 11pt, below: 12pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(font: font-head, size: heading2-size, fill: red, style: "italic", body))
})

#let refs(body) = block(above: 5pt, below: 12pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(font: font-head, size: refs-size, fill: red, body))
})

#let ms(body) = block(above: 10pt, below: 3pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(
    font: font-head,
    size: 10pt,
    fill: red,
    weight: "medium",
    tracking: 1.15pt,
    smallcaps(body),
  ))
})

#let acrostic(hebrew, translit) = block(above: 10pt, below: 3pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, {
    text(font: font-hebrew, size: 12pt, fill: red, weight: "medium", lang: "he", hebrew)
    if translit != "" {
      h(1.2mm)
      text(font: font-head, size: 8pt, fill: red, weight: "medium", tracking: 0.9pt, smallcaps(translit))
    }
  })
})

#let dblock(above: 3pt, vnum: none, chap: none, body) = block(above: above, below: 9pt, width: 100%, sticky: true, {
  set par(justify: false, leading: 6pt, spacing: 0pt, first-line-indent: 0pt)
  // Centred titles cannot host the page-anchored vn() box, so place the first
  // verse/chapter numbers against the block's top-left corner and baseline.
  let title-cap = 0.65 * 9pt
  if vnum != none and chap == none {
    place(top + left, dx: -(vn-right + vn-width), dy: title-cap - 0.65 * verse-size,
      box(width: vn-width, align(right, vn-text(vnum))))
  }
  if chap != none {
    place(top + left, dx: -(chap-right + chap-width), dy: title-cap - 0.65 * chapter-size,
      box(width: chap-width, align(right, chap-text(chap))))
  }
  align(center, text(font: font-head, size: 9pt, style: "italic", body))
})

#let pc(body) = block(above: 8pt, below: 3pt, width: 100%, sticky: true, {
  set par(justify: false, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(
    font: font-head,
    size: 9.5pt,
    fill: red,
    weight: "medium",
    tracking: 0.8pt,
    smallcaps(body),
  ))
})

// ---------- Prose ----------
#let textnote(above: 7pt, body) = block(above: above, below: 0pt, width: 100%, sticky: true, {
  set par(justify: false, leading: 6.5pt, spacing: 0pt, first-line-indent: 0pt)
  align(center, text(size: 9pt, fill: caption-gray, body))
})

#let para(above: 6.5pt, indent: para-indent, sticky: false, gray: false, body) = block(above: above, below: 0pt, width: 100%, sticky: sticky, {
  set par(justify: true, leading: body-leading, spacing: 0pt, first-line-indent: (amount: indent, all: true))
  if gray { par(text(fill: bracket-gray, body)) } else { par(body) }
})

// A paragraph with footnotes must not sit inside a block: Typst keeps the
// block intact and can push the footnote alone to the next page.  A top-level
// paragraph breaks normally and takes its closing line and note together.
#let fnpara(above: 6.5pt, indent: para-indent, gray: false, body) = {
  v(above, weak: true)
  set par(justify: true, leading: body-leading, spacing: 0pt, first-line-indent: (amount: indent, all: true))
  if gray { par(text(fill: bracket-gray, body)) } else { par(body) }
}

#let dc-box = 34pt // from cap-height of line 1 to baseline of line 3, leaving air above line 4

#let dc-letter-size(letter, size-box: dc-box) = {
  let probe = text(font: font-drop, weight: "bold", size: 1em, top-edge: "bounds", bottom-edge: "bounds", letter)
  let base = measure(probe)
  size-box * 0.68 / base.height * 1em
}

// A red woodcut-style initial: solid red block, knocked-out white blackletter
// and an inner white keyline.  It replaces the sampler's cut ornament but keeps
// its square footprint inside the three-line space.
#let dc-letter(letter, size-box: dc-box, gray: false) = context {
  // Opening quotes sit in the text block just before the initial; only the
  // first real letter goes inside the red box.  A chapter that opens inside a
  // bracketed passage gets a plain dark-gray initial instead.
  let raw = if type(letter) == str { letter } else { to-string(letter) }
  let glyphs = raw.clusters()
  let core = if glyphs.len() > 0 { glyphs.last() } else { raw }
  let lead = if glyphs.len() > 1 { glyphs.slice(0, glyphs.len() - 1).join() } else { "" }
  let size = dc-letter-size(core, size-box: size-box)
  let quote-text(it) = text(
    font: font-body,
    size: 22pt,
    fill: if gray { bracket-gray } else { ink },
    top-edge: "bounds",
    bottom-edge: "bounds",
    it,
  )
  let quote-w = if lead != "" { measure(quote-text(lead)).width } else { 0pt }
  let quote-gap = if lead != "" { 1.5pt } else { 0pt }
  let initial = if gray {
    box(width: size-box, height: size-box, {
      place(center + horizon, text(
        font: font-drop,
        weight: "bold",
        fill: bracket-gray,
        size: size,
        top-edge: "bounds",
        bottom-edge: "bounds",
        core,
      ))
    })
  } else {
    box(width: size-box, height: size-box, fill: red, {
      place(center + horizon, text(
        font: font-drop,
        weight: "bold",
        fill: paper,
        size: size,
        top-edge: "bounds",
        bottom-edge: "bounds",
        core,
      ))
      place(center + horizon, rect(
        width: size-box - 3.4pt,
        height: size-box - 3.4pt,
        stroke: 0.5pt + paper,
      ))
    })
  }
  box(width: quote-w + quote-gap + size-box, height: size-box, {
    if lead != "" {
      place(top + left, dy: 1.5pt, quote-text(lead))
    }
    place(top + left, dx: quote-w + quote-gap, initial)
  })
}

#let drop-para(letter, above: 3pt, gray: false, body) = context {
  block(above: above, below: 0pt, width: 100%, {
    set par(justify: true, leading: body-leading, spacing: 0pt, first-line-indent: 0pt)
    dropcap(
      height: dc-height,
      gap: dc-gap,
      hanging-indent: 0mm,
      justify: true,
      transform: l => dc-letter(l, gray: gray),
      top-edge: "bounds",
      bottom-edge: "bounds",
      letter,
      if gray { text(fill: bracket-gray, body) } else { body },
    )
  })
}

#let lf-block(above: 6.5pt, body) = block(above: above, below: 0pt, width: 100%, pad(left: block-indent, right: block-indent, {
  set par(justify: true, leading: body-leading, spacing: 0pt, first-line-indent: 0pt)
  body
}))

#let list-item(above: 6.5pt, level: 1, body) = {
  let ind = if level == 2 { list-indent * 2 } else { list-indent }
  block(above: above, below: 0pt, width: 100%, pad(left: ind, {
    set par(justify: true, leading: body-leading, spacing: 0pt, first-line-indent: 0pt, hanging-indent: 0pt)
    body
  }))
}

// ---------- Poetry ----------
// One grid cell per line: this keeps the 13 pt line pitch and lets the
// page-anchored verse numbers measure their own line correctly.
#let poem-stanza(above: 6.5pt, lines: ()) = block(above: above, below: 0pt, width: 100%, {
  grid(
    columns: (1fr,),
    rows: (13pt,) * lines.len(),
    column-gutter: 0pt,
    row-gutter: 0pt,
    ..lines.map(l => grid.cell(align(left + top, block(width: 100%, height: 13pt, {
      set par(justify: false, leading: body-leading, spacing: 0pt, first-line-indent: 0pt)
      l
    })))),
  )
})

// First three lines of a psalm opening, set in a three-row grid so the
// ornamental initial can span exactly three lines while the poetry indents and
// verse numbers stay intact.
// The poem initial is slightly smaller than the prose one so it ends at the
// baseline of line 3 and leaves air above the fourth line.
#let dc-poem-box = 34pt

#let poem-dc-stanza(letter, above: 3pt, lines: ()) = context {
  block(above: above, below: 0pt, width: 100%, {
    grid(
      columns: (dc-poem-box + dc-gap, 1fr),
      rows: (13pt, 13pt, 13pt),
      column-gutter: 0pt,
      row-gutter: 0pt,
      grid.cell(rowspan: 3, align(left + top, dc-letter(letter, size-box: dc-poem-box))),
      ..lines.map(l => grid.cell(align(left + top, block(width: 100%, height: 13pt, {
        set par(justify: false, leading: body-leading, spacing: 0pt, first-line-indent: 0pt)
        l
      })))),
    )
  })
}
