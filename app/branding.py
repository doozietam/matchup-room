"""A shared, dependency-free wordmark for the app and standalone brief."""

BRAND_CSS = """
.mr-brand { display:flex; align-items:center; gap:.7em; font-size:1.1rem; }
.mr-brand-mark { display:grid; place-items:center; width:2.3em; height:2.3em; flex:none;
                 border-radius:.42em; background:#15634d; border:1px solid #6fb696; }
.mr-brand-pitch { position:relative; width:.8em; height:1.58em; border:1px solid #e6f4eb;
                  border-radius:.12em; background:#246f55; }
.mr-brand-pitch::before, .mr-brand-pitch::after { content:""; position:absolute; left:-.12em;
                    right:-.12em; height:1px; background:#e6f4eb; }
.mr-brand-pitch::before { top:.29em; }
.mr-brand-pitch::after { bottom:.29em; }
.mr-brand-name { display:block; color:inherit; margin:0; padding:0; font-size:1.1em;
                 font-weight:750; line-height:1.15; }
.mr-brand-subtitle { display:block; color:inherit; opacity:.86; font-size:.62em;
                     line-height:1.22; margin-top:.18em; }
"""


def brand(*, title=False):
    element = "h1" if title else "strong"
    return ('<div class="mr-brand"><span class="mr-brand-mark" aria-hidden="true">'
            '<span class="mr-brand-pitch"></span></span><div>'
            f'<{element} class="mr-brand-name">Matchup Room</{element}>'
            '<span class="mr-brand-subtitle">Cricket opposition intelligence</span></div></div>')
