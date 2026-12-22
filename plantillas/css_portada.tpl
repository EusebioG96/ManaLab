{{> css_fuentes}}
/* Portada V3 (diseño aprobado). Paleta: fondo #0d100f, paneles #111513, texto #ece6d6, acento #e2b45c.
   Marcellus en titulares, Geist en texto y Geist Mono en etiquetas; japonés, coreano y chino, con fuentes del sistema. */
:root{color-scheme:dark;--gold:#e2b45c;--paper:#ece6d6;--line:#ece6d625;--muted:#b9b2a1;
--fondo:#0d100f;--fondo2:#111513;--panel:#141917;--panel2:#1b211e;--linea:#ece6d625;--linea2:#ece6d651;--texto:#ece6d6;--texto2:#b9b2a1;--apagado:#9a9484;--oro:#e2b45c;
--f-display:"Marcellus", "Marcellus Reserva",Georgia,"Times New Roman",serif;--f-texto:"Geist", "Geist Reserva","Segoe UI",system-ui,-apple-system,sans-serif;--f-mono:"Geist Mono", "Geist Mono Reserva",ui-monospace,"Cascadia Mono",Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:68px}
body{margin:0;background:#0d100f;color:var(--paper);font:16px/1.6 var(--f-texto)}
body:has(dialog[open]){overflow:hidden}
a,button,summary{color:inherit;text-decoration:none;cursor:pointer}
button{background:none;border:none;padding:0;font:inherit}
a:hover,button:hover,section a:not(.btn):not(.frame),em,small{color:var(--gold)}
em{font-style:normal}
a:hover{text-decoration:underline;text-underline-offset:5px}
a.btn:hover,a.frame:hover{text-decoration:none}
:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
.wrap{width:min(1200px,89%);margin:auto}
header{position:sticky;top:0;background:#0d100ff5;z-index:5;border-bottom:1px solid var(--line)}
.bar,.brand,nav,.actions,.btn,.cap,.caption{display:flex;align-items:center;gap:12px}
.bar{height:74px;gap:30px;font-size:14px;color:var(--muted)}
.brand{font:25px var(--f-display);color:var(--paper);margin-right:auto;gap:9px}
.brand img{width:37px;height:37px}
nav{gap:30px;margin-right:10px}
svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.55;stroke-linecap:round;stroke-linejoin:round;vertical-align:middle;flex:none}
.btn{display:inline-flex;justify-content:center;min-height:50px;border-radius:4px;padding:0 21px;background:var(--paper);font:600 15px var(--f-texto);color:#0d100f;gap:9px;border:1px solid transparent;transition:.2s}
.btn:hover{background:white;color:black;text-decoration:none;transform:translateY(-2px)}
.alt{background:transparent;color:var(--paper);border-color:#ece6d651}
.alt:hover{background:#ffffff0b;color:var(--paper);border-color:var(--paper)}
header .btn,.price .btn{min-height:40px;padding:0 16px;font-size:14px}
.copy{display:none}
.aviso-version{border-bottom:1px solid var(--line);font-size:14px;color:var(--paper)}
.aviso-version .envoltura{display:flex;align-items:center;justify-content:space-between;gap:10px 18px;flex-wrap:wrap;padding:9px max(5.5%,calc((100% - 1200px)/2))}
.aviso-version b{color:var(--gold);font-weight:500}
.aviso-version a{color:var(--muted);white-space:nowrap;text-decoration:underline}
.aviso-version span a{white-space:normal}
section{padding:94px 0}
.sky{background:radial-gradient(ellipse at 75% 39%,#273c32 0,transparent 58%),linear-gradient(115deg,#101512,#0c100e);overflow:hidden}
.hero,.split{display:grid;grid-template-columns:42% 54%;gap:4%;align-items:center}
.hero{padding:clamp(64px,6.1vw,100px) 0}
.hero>div{position:relative;min-width:0}
small,.meta,.cap,.caption{font:12px/1.6 var(--f-mono)}
small{text-transform:uppercase;letter-spacing:1.55px;display:block;font-size:11.5px}
h1,h2,h3{font:400 44px/1.13 var(--f-display);margin:16px 0;letter-spacing:-.025em}
h1{font-size:clamp(53px,5.55vw,78px);line-height:1.03;margin:22px 0;letter-spacing:-.038em}
p{color:var(--muted);margin:14px 0 23px}
.hero .lead{font-size:clamp(17px,1.34vw,19px);max-width:455px;margin-bottom:29px}
.actions{flex-wrap:wrap}
.meta{color:#aea999;margin:15px 0 0}
.screen,.frame,dialog{background:#111613;border:1px solid #ece6d63d;border-radius:8px;overflow:hidden;position:relative;box-shadow:0 18px 48px #0005}
.screen{box-shadow:0 28px 68px #0008,0 0 0 6px #ffffff04}
.cap,.caption{justify-content:space-between;font-size:11px;color:var(--muted);position:relative}
.cap{background:#1b211e;padding:9px 15px;border-bottom:1px solid var(--line)}
.cap span:first-child{color:var(--paper)}
.cap svg{width:16px}
.caption{padding:14px 0 0}
.caption button{color:var(--paper)}
#toggle{min-height:32px;min-width:44px;padding:4px 10px;margin:-4px 0 -4px -10px}
.screen>button.expand{position:absolute;right:8px;top:6px;width:30px;height:28px;display:grid;place-items:center;color:var(--muted);z-index:1}
video,.frame img,dialog img{width:100%;display:block;height:auto}
#intro{aspect-ratio:16/9;background:#111613;cursor:pointer}
.band,.end{background:#111513;border-block:1px solid var(--line)}
b{color:var(--paper);font-weight:600}
.center{text-align:center}
.grid,.plans{display:grid}
.grid{grid-template-columns:repeat(3,1fr);gap:30px;text-align:left;margin:44px 0 20px}
.frame{width:100%;display:block;transition:.25s}
.frame:hover{border-color:var(--gold);transform:translateY(-3px)}
.frame>i,.screen i{position:absolute;inset:0;margin:auto;display:grid;place-items:center;width:52px;height:52px;border-radius:50%;background:#0d100fe0;border:1px solid #ece6d699;color:var(--paper);pointer-events:none}
.frame:hover>i{background:var(--paper);color:#111}
.grid small{margin-top:24px}
h3{font-size:25px;margin:10px 0}
.split{grid-template-columns:54% 40%;gap:6%}
.tienda{border-top:1px solid var(--line);margin-top:24px;padding-top:20px}
.tienda p{margin:0;font-size:17px;font-weight:500;color:var(--paper)}
.tienda-accion{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px;margin:14px 0 12px;color:var(--muted)}
.tienda-accion b{color:var(--paper);font-weight:600}
.btn.tienda-boton{min-height:54px;padding:0 20px 0 8px;gap:13px;background:var(--gold);box-shadow:0 6px 26px #e2b45c3d}
.btn.tienda-boton:hover{background:#f0c878;color:#0d100f}
.tienda-icono{display:grid;place-items:center;flex:none;width:40px;height:40px;border-radius:4px;background:#0d100f}
.tienda-icono img{display:block;width:34px;height:34px}
.tienda p.tienda-aviso{font-size:13px;font-weight:400;color:var(--muted)}
.reverse,.price{grid-template-columns:40% 54%}
.steps em,.plans em{font:34px var(--f-display)}
.steps article{border-top:1px solid #e2b45c55;padding-top:20px}
.plans{grid-template-columns:1fr 1fr;gap:15px}
.plans article{border:1px solid var(--line);border-radius:6px;padding:24px;background:#141917;display:flex;flex-direction:column;align-items:flex-start;gap:6px}
.plans h3,.plans p{width:100%}
.plans article:first-child{border-color:#e2b45c80}
.plans .btn{margin-top:auto}
.plans article em{line-height:1.1}
#preguntas{max-width:820px;padding-top:25px}
details{border-bottom:1px solid var(--line)}
summary{cursor:pointer;list-style:none;padding:19px 0;font-size:18px}
summary::-webkit-details-marker{display:none}
#preguntas summary:after{content:'+';float:right;color:var(--gold)}
#preguntas details[open]>summary:after{content:'−'}
#preguntas details p{margin-top:0}
.end{background:radial-gradient(ellipse at bottom,#23392f,#111513 75%)}
footer{padding:25px 0}
footer p{font-size:12px;color:#9a9484}
dialog{padding:0;width:min(1100px,95vw);max-height:95dvh;color:var(--paper)}
dialog::backdrop{background:#030604de}
dialog video,dialog img{max-height:75dvh;object-fit:contain}
dialog .caption{padding:10px 15px}
#close{font-size:25px;line-height:1;color:var(--paper)}
[hidden]{display:none!important}
.hero{grid-template-columns:43% 53%;padding:clamp(60px,6.6vw,102px) 0}
.sky{background:radial-gradient(ellipse at 80% 36%,#1e2d27,transparent 65%)}
h1{font-size:clamp(48px,4.65vw,67px);line-height:1.09;letter-spacing:-.036em}
.hero .btn{padding-inline:16px}
.hero .actions{gap:10px}
.totals{display:grid;grid-template-columns:1.25fr .75fr;align-items:center;padding:27px 0}
.totals>div{display:flex;align-items:center;justify-content:center;gap:12px;color:var(--muted);font-size:15px;flex-wrap:wrap;text-align:center;padding:0 6px}
.totals>div+div{border-left:1px solid var(--line)}
.totals:has(>div:only-child){grid-template-columns:1fr}
strong{font:36px var(--f-display);color:var(--paper)}
.totals a{font:12px var(--f-mono);color:var(--gold)}
.totals a{display:inline-flex;align-items:center;min-height:24px}
.brand{min-height:44px}
.meta a{display:inline-flex;align-items:center;min-height:24px}
.cap button{display:grid;place-items:center;min-width:28px;min-height:28px;margin:-6px -6px -6px 0}
.totals .corte{font:12px var(--f-mono)}
#funciones{text-align:left;padding-block:70px}
#funciones>.btn{display:none}
#funciones .grid{margin-bottom:0}
.grid small{letter-spacing:.5px;text-transform:none;font-size:13px}
.grid p{margin-bottom:0}
.grid article{min-width:0}
.btn{white-space:normal;text-align:center;line-height:1.28;padding-block:9px}
header .bar,nav{gap:20px}nav{margin:0}header a{white-space:nowrap}
footer .bar,footer .fila{display:flex;flex-wrap:wrap;align-items:center;gap:8px 22px;height:auto;min-height:74px;font-size:14px;color:var(--muted)}
footer .guias{min-height:0;padding:6px 0}
footer .guias b{color:var(--paper);font-weight:600}
footer .legal{margin-top:14px}
.hero h1{font-size:clamp(44px,4.9vw,70px);line-height:1.04}
:lang(en) .hero h1{font-size:clamp(50px,5.25vw,74px)}
html:is(:lang(ja),:lang(zh-Hans),:lang(ko)){--east:"Yu Gothic","Microsoft YaHei","Malgun Gothic",sans-serif}
html:lang(ko){--east:"Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
html:lang(zh-Hans){--east:"Microsoft YaHei","PingFang SC",sans-serif}
html:is(:lang(ja),:lang(zh-Hans),:lang(ko)) :is(h1,h2,h3,strong){font-family:var(--f-display),"Yu Mincho","Songti SC","SimSun","Batang",var(--east);line-height:1.27}
html:is(:lang(ja),:lang(zh-Hans),:lang(ko)) :is(p,.btn,nav,summary,small,li){font-family:var(--f-texto),var(--east)}
html:is(:lang(ja),:lang(zh-Hans),:lang(ko)) small{letter-spacing:.04em}
html:lang(ja) .hero h1{font-size:min(4.3vw,60px)}
/* selector de idioma: enlaces rastreables en un <details> (sin JS) */
.idiomas{position:relative;border:0}
.idiomas>summary{display:flex;align-items:center;justify-content:center;font:13px var(--f-mono);background:#141917;border:1px solid #ece6d640;color:var(--paper);min-width:60px;height:36px;border-radius:4px;padding:0 8px;cursor:pointer;margin:0;gap:6px}
.idiomas>summary:after{content:'▾';font-size:10px;float:none;color:var(--gold)}
.idiomas[open]>summary{border-color:var(--gold)}
.idiomas ul{position:absolute;right:0;top:calc(100% + 6px);margin:0;padding:6px;list-style:none;background:#141917;border:1px solid #ece6d63d;border-radius:6px;min-width:190px;box-shadow:0 18px 48px #0008;z-index:6;display:grid;gap:2px}
.idiomas li a{display:block;padding:8px 12px;border-radius:4px;color:var(--paper);font-size:14px;white-space:nowrap}
.idiomas li a:hover{background:#ffffff0d;text-decoration:none}
.idiomas li a[aria-current="true"]{color:var(--gold)}
/* menú de teléfono: <details> sin JS */
.menu{display:none;border:0}
.menu>summary{display:grid;place-items:center;width:40px;height:40px;padding:0;margin:0;border:1px solid #ece6d640;border-radius:4px;background:#141917;color:var(--paper)}
.menu>summary:after{content:none}
.menu .menu-caja{position:absolute;top:100%;left:0;width:100%;padding:18px 6% 22px;background:#141917;border-bottom:1px solid var(--line);display:grid;gap:4px}
.menu .menu-caja nav{display:grid;gap:4px;margin:0}
.menu .menu-caja a{display:flex;align-items:center;min-height:44px;font-size:16px;color:var(--paper)}
header .wrap{position:relative}
.envoltura{width:min(1200px,89%);margin:auto}
.aviso-version .envoltura{width:auto;margin:0}
.boton{display:inline-flex;align-items:center;justify-content:center;min-height:50px;border-radius:4px;padding:9px 21px;background:var(--paper);font:600 15px/1.28 var(--f-texto);color:#0d100f;gap:9px;border:1px solid transparent;cursor:pointer;text-align:center}
.boton:hover{background:#fff;color:#000;text-decoration:none}
.eti{font:11.5px var(--f-mono);letter-spacing:1.55px;text-transform:uppercase;color:var(--gold)}
/* vídeo, capturas y avisos conservados de la portada anterior */
.hero-cita,.cita-hero{margin-top:16px}
.nota-descarga{margin:10px 0 0;font-size:14px;color:var(--muted)}
.nota-descarga a{color:inherit;text-decoration:underline}
.nota-smartscreen{margin:12px auto 0;font-size:14px;color:var(--muted);max-width:720px}
.nota-smartscreen b{color:var(--paper)}
.steps+p,.paso-descarga{margin:20px 0 0}
.center details{max-width:720px;margin:14px auto 0;text-align:left;border:0}
.center details summary{font-size:15px;color:var(--gold);padding:8px 0}
.center details p{font-size:14px}
.ruta{font:13px var(--f-mono);background:#1b211e;border:1px solid var(--line);border-radius:4px;padding:2px 7px;color:var(--paper);white-space:nowrap}
@media(max-width:640px){html:not([lang="ja"]) .ruta{display:inline-block;max-width:100%;white-space:normal;overflow-wrap:anywhere;vertical-align:baseline}}
.enlaces-extra p{margin:6px 0}
.enlaces-extra a{display:inline-block;padding:3px 0;min-height:24px}
.pronto{color:var(--muted);font-size:16px}
.apoyo{margin-top:24px;display:grid;grid-template-columns:minmax(0,1fr);gap:40px;align-items:center;background:#141917;border:1px solid var(--linea2);border-radius:8px;padding:34px}
.apoyo h3{font-size:clamp(26px,3vw,34px);line-height:1.12;margin:12px 0}
.apoyo p{color:var(--muted);margin:0 0 12px}
.apoyo .eti{font:11.5px var(--f-mono);letter-spacing:1.55px;text-transform:uppercase;color:var(--gold)}
.b-metafy{display:inline-flex;align-items:center;gap:14px;min-height:56px;padding:0 24px 0 18px;border-radius:6px;border:1.5px solid transparent;background:linear-gradient(#141917,#141917) padding-box,linear-gradient(100deg,#F9CED5,#FFE7B7 53%,#D4F2FE) border-box;color:var(--paper);font:600 16px var(--f-texto)}
.b-metafy:hover{text-decoration:none;color:var(--paper)}
.b-metafy img{height:30px;width:auto}
.price+.wrap .apoyo,.apoyo-caja{margin-top:0}
.contacto{max-width:680px;display:grid;gap:16px;margin:30px auto 0;text-align:left}
.contacto label{display:grid;gap:6px;color:var(--muted);font-size:15px}
.contacto input,.contacto select,.contacto textarea{background:#0d100fb3;color:var(--paper);border:1px solid var(--linea2);border-radius:4px;min-height:42px;padding:10px 12px;font:inherit}
.contacto .casilla{display:flex;gap:10px;align-items:flex-start}
.contacto .casilla input{margin-top:5px;min-height:0}
.rejilla-contacto{display:grid;grid-template-columns:1fr 1fr;gap:16px}
#contacto .cab-sec{text-align:center}
#contacto{max-width:820px}
/* teléfono: en lugar del ZIP, «envíate el enlace» (lo monta descarga.js solo en pantalla estrecha y táctil) */
.movil-caja{scroll-margin-top:84px;margin-top:14px;padding:18px;background:#141917;border:1px solid var(--linea2);border-radius:8px;text-align:left}
.movil-tit{margin:0 0 6px;font:600 20px/1.2 var(--f-texto);color:var(--paper)}
.movil-tit:has(+ .movil-correo){display:none}
.movil-txt{margin:0 0 14px;color:var(--muted);font-size:15px}
.movil-caja .btn{white-space:normal;text-align:center;justify-content:center;width:100%}
.movil-caja p{margin:10px 0 0}
.movil-zip{margin:14px 0 0;font-size:14px}
.movil-zip a{color:var(--muted);text-decoration:underline;text-underline-offset:3px;display:inline-flex;align-items:center;min-height:44px}
.movil-estado{margin:10px 0 0;font-size:14px;font-weight:600;color:var(--gold);overflow-wrap:anywhere}
.movil-estado:empty{display:none}
.movil-correo{margin:0 0 14px}
.movil-correo .movil-txt{margin-bottom:10px}
.movil-caja p:has(>[data-compartir])~.movil-correo{margin-top:14px;padding-top:14px;border-top:1px solid var(--linea2)}
.movil-correo-fila{display:flex;gap:8px;align-items:stretch}
.movil-correo-fila input{flex:1 1 auto;min-width:0;font:16px var(--f-texto);color:var(--paper);background:#1b211e;border:1px solid var(--linea2);border-radius:8px;padding:10px 12px}
.movil-caja .movil-correo-fila .btn{width:auto;flex:0 0 auto}
.movil-correo-nota{margin:8px 0 0;font-size:13.5px;color:var(--muted)}
.movil-correo-estado{margin:8px 0 0;font-size:14px;font-weight:600;color:var(--gold);overflow-wrap:anywhere}
.movil-correo-estado.error{color:#ff9b9b}
.movil-correo-estado:empty{display:none}
html.movil .aviso-version,html.movil .hero .actions .btn[data-a-bloque]{display:none}
html.movil .hero .actions{margin-top:16px}
@media(scripting:enabled) and (max-width:767px) and (pointer:coarse){.aviso-version,.hero .actions .btn[data-a-bloque]{display:none}.hero h1+div[data-movil-aqui]:empty{min-height:200px;margin-top:14px}}
@media(scripting:enabled) and (max-width:480px) and (pointer:coarse){.hero h1+div[data-movil-aqui]:empty{min-height:240px}}
.dlg-muestra{padding:10px 15px}
@media(max-width:1210px){header .bar{gap:12px}header .bar>nav{display:none}.menu{display:block}.menu .menu-caja{width:100vw;left:calc(50% - 50vw)}}
@media(max-width:1160px){.hero .btn{padding:0 10px;font-size:13px}
.hero{grid-template-columns:46% 51%;gap:3%}
.price{grid-template-columns:1fr}
.totals>div{font-size:13px;gap:8px}strong{font-size:30px}}
@media(max-width:1050px){.hero .btn{min-height:43px}.totals>div{gap:6px}}
@media(max-width:960px){.hero,.split{grid-template-columns:1fr;gap:38px;max-width:720px}
.hero{text-align:center}
.hero .lead{margin-inline:auto}
.actions{justify-content:center}
.hero h1,:lang(en) .hero h1,html:lang(ja) .hero h1{font-size:min(9vw,62px)}
.totals>div{flex-direction:column;gap:3px}
.grid{gap:16px}
.split>.frame:first-child{order:2}
section{padding:60px 0}
footer .bar{flex-wrap:wrap;height:auto}
footer .brand{width:100%}}
@media(max-width:740px){.grid,.plans{grid-template-columns:1fr}
.grid{gap:32px;margin-top:30px}
.bar{gap:8px;height:62px}
.brand{font-size:18px;gap:5px}
.brand img{width:30px;height:30px}
header .wrap{width:94%}
header .btn{font-size:12px;padding:6px 9px;min-height:33px}
header .btn svg{display:none}
.idiomas>summary{min-width:49px;font-size:12px;height:32px;padding:2px 6px}
.hero{padding:39px 0;gap:28px}
.hero h1,:lang(en) .hero h1,html:lang(ja) .hero h1{font-size:clamp(32px,10.5vw,55px);margin:16px 0}
.hero .lead{font-size:16px;margin-bottom:20px}
small{font-size:10px;letter-spacing:1px}
.actions,.hero .actions{gap:7px}
.hero .btn{font-size:12px;padding-inline:8px;min-height:42px;gap:6px}
.btn svg{width:16px}
.copy{display:inline-block;color:var(--gold);font-size:13px;margin-top:12px;min-height:44px}
.totals{padding:21px 0;align-items:start;grid-template-columns:1.2fr .8fr}
.totals>div{font-size:11px;padding:0;gap:5px}
.totals:has(>div:only-child){grid-template-columns:1fr}
strong{font-size:28px}
h2{font-size:35px}
.price h2{font-size:31px}
.cap,.caption,.meta{font-size:10px}
.caption{gap:6px}.caption span{text-align:right}
.meta{line-height:1.7}
.split{gap:20px}
summary{font-size:16px}
.steps{gap:0}
.grid p{margin-bottom:20px}
#funciones{padding:34px 0 48px}
.grid h3{margin:7px 0}
.grid small{margin-top:16px}
.hero .actions:has(.btn:nth-child(2)){flex-wrap:wrap}
.apoyo{padding:24px 18px}
.rejilla-contacto{grid-template-columns:minmax(0,1fr)}
footer .fila a,footer .guias a{display:inline-flex;align-items:center;min-height:44px}
footer .fila{gap:0 20px}}
@media(max-width:560px){.hero .actions .btn:only-child{width:100%}}
@media(max-width:465px){html:not(:lang(en)) .hero .actions .btn{width:100%}.hero .actions .btn{font-size:14px}html:lang(en) .hero .actions .btn{font-size:12px}}
@media(max-width:380px){header .brand img{display:none}header .bar{gap:6px}header .btn{font-size:11px;padding-inline:5px}.totals>div{font-size:10px}.caption{font-size:9px}.actions .btn{width:100%}.hero small{font-size:9px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}
