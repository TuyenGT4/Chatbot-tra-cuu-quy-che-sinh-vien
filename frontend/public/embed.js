/*
 * Nhúng chat widget vào website bất kỳ bằng một dòng:
 *   <script src="https://dia-chi-widget/embed.js" data-api-base="https://dia-chi-api"></script>
 * Tùy chọn: data-widget-url (mặc định: thư mục chứa embed.js), data-title.
 * Nút và khung nằm trong Shadow DOM, nội dung chat nằm trong iframe nên không ảnh hưởng CSS của trang.
 */
(function () {
  'use strict'
  if (window.__epuChatEmbed) return
  window.__epuChatEmbed = true

  var CHANNEL = 'epu-chat'
  var script = document.currentScript || document.querySelector('script[src*="embed.js"]')
  if (!script) return
  var title = script.dataset.title || 'Tra cứu quy chế EPU'
  var widgetUrl
  try {
    widgetUrl = new URL(script.dataset.widgetUrl || './', script.dataset.widgetUrl ? document.baseURI : script.src)
    if (!/^https?:$/.test(widgetUrl.protocol)) throw new Error('chỉ hỗ trợ http/https')
  } catch (err) {
    console.error('[epu-chat] data-widget-url không hợp lệ:', err)
    return
  }
  widgetUrl.searchParams.set('embed', '1')
  widgetUrl.searchParams.set('title', title)
  widgetUrl.searchParams.set('host', location.origin)
  if (script.dataset.apiBase) widgetUrl.searchParams.set('api', script.dataset.apiBase)

  // Điện thoại dọc (hẹp) và điện thoại ngang (thấp) đều dùng toàn màn hình
  var FULLSCREEN = '(max-width:479.98px),(max-height:500px)'
  var CSS =
    ':host{all:initial;position:fixed;inset:auto 0 0 auto;z-index:2147483000;font-family:system-ui,sans-serif}' +
    '.btn{position:fixed;right:20px;bottom:20px;width:58px;height:58px;padding:0;border:0;border-radius:50%;cursor:pointer;' +
    'display:grid;place-items:center;background:#0b4a8f;color:#fff;box-shadow:0 6px 20px rgba(0,0,0,.28);transition:transform .18s,background .18s}' +
    '.btn:hover{background:#083a70;transform:scale(1.06)}' +
    '.btn:focus-visible{outline:3px solid #fff;box-shadow:0 0 0 6px #0b4a8f}' +
    '.btn svg{grid-area:1/1;transition:opacity .18s,transform .18s}' +
    '.x,.open .chat{opacity:0;transform:rotate(-45deg)}.open .x{opacity:1;transform:none}' +
    '.tip{position:fixed;right:88px;bottom:33px;padding:7px 12px;border-radius:8px;background:#1c2733;color:#fff;font-size:13.5px;' +
    'white-space:nowrap;opacity:0;pointer-events:none;transform:translateX(6px);transition:opacity .18s,transform .18s}' +
    '.btn:hover+.tip,.btn:focus-visible+.tip{opacity:1;transform:none}.open .tip{display:none}' +
    '.panel{position:fixed;right:20px;bottom:90px;width:380px;height:580px;max-height:calc(100vh - 110px);overflow:hidden;' +
    'border-radius:16px;background:#f5f7fa;box-shadow:0 12px 40px rgba(0,0,0,.3);transform-origin:bottom right;' +
    'opacity:0;visibility:hidden;transform:translateY(16px) scale(.96);transition:opacity .2s,transform .2s,visibility .2s}' +
    '.open .panel{opacity:1;visibility:visible;transform:none}' +
    // Tablet dọc và màn hình lớn: khung rộng hơn để đọc bảng, nguồn trích dẫn dễ hơn
    '@media (min-width:768px) and (min-height:900px){.panel{width:420px;height:680px}}' +
    '@media (min-width:1600px) and (min-height:900px){.panel{width:460px;height:760px}}' +
    'iframe{display:block;width:100%;height:100%;border:0}' +
    // --vv-*: vùng còn thấy được khi bàn phím ảo mở (xem fitViewport)
    '@media ' + FULLSCREEN + '{.panel{inset:0;top:var(--vv-top,0);bottom:auto;width:100%;height:var(--vv-height,100%);max-height:none;border-radius:0}' +
    '.btn{right:16px;bottom:16px}.open .btn{display:none}.tip{display:none}}' +
    '@media (prefers-reduced-motion:reduce){*{transition:none!important}}'
  var HTML =
    '<div class="root"><button class="btn" type="button" aria-expanded="false">' +
    '<svg class="chat" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.4 8.4 0 0 1-12.3 7.4L3 21l2.1-5.7A8.4 8.4 0 1 1 21 11.5z"/><path d="M9 10h7M9 13.5h4.5"/></svg>' +
    '<svg class="x" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>' +
    '</button><span class="tip" aria-hidden="true"></span><div class="panel"></div></div>'

  function mount() {
    var host = document.createElement('div')
    var shadow = host.attachShadow({ mode: 'open' })
    shadow.innerHTML = '<style>' + CSS + '</style>' + HTML
    var root = shadow.querySelector('.root')
    var button = shadow.querySelector('.btn')
    var iframe = null
    var ready = false
    var isOpen = false
    shadow.querySelector('.tip').textContent = title

    function notifyOpen() {
      if (ready && isOpen) iframe.contentWindow.postMessage({ channel: CHANNEL, type: 'open' }, widgetUrl.origin)
    }
    function setOpen(next) {
      isOpen = next
      if (isOpen && !iframe) {
        iframe = document.createElement('iframe') // chỉ tải widget ở lần mở đầu tiên
        iframe.title = title
        iframe.src = widgetUrl.href
        shadow.querySelector('.panel').appendChild(iframe)
      }
      root.classList.toggle('open', isOpen)
      button.setAttribute('aria-expanded', String(isOpen))
      button.setAttribute('aria-label', (isOpen ? 'Đóng: ' : 'Mở: ') + title)
      if (isOpen) notifyOpen()
      else button.focus()
    }

    // Bàn phím ảo che phần dưới trang mà không đổi kích thước layout: co khung theo vùng nhìn thấy để ô nhập không bị che
    function fitViewport() {
      var vv = window.visualViewport
      if (vv.scale > 1.01) return // người dùng đang phóng to trang
      root.style.setProperty('--vv-top', vv.offsetTop + 'px')
      root.style.setProperty('--vv-height', vv.height + 'px')
    }
    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', fitViewport)
      window.visualViewport.addEventListener('scroll', fitViewport)
      fitViewport()
    }

    button.setAttribute('aria-label', 'Mở: ' + title)
    button.addEventListener('click', function () { setOpen(!isOpen) })
    window.addEventListener('message', function (ev) {
      if (!iframe || ev.source !== iframe.contentWindow || ev.origin !== widgetUrl.origin) return
      if (!ev.data || ev.data.channel !== CHANNEL) return
      if (ev.data.type === 'close') setOpen(false)
      else if (ev.data.type === 'ready') { ready = true; notifyOpen() }
    })
    document.body.appendChild(host)
  }

  if (document.body) mount()
  else document.addEventListener('DOMContentLoaded', mount)
})()
