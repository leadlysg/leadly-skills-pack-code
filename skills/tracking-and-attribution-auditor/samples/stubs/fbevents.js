/* Test stand-in for Meta's fbevents.js. NOT Meta's code. It only turns fbq() calls into requests shaped like
   https://www.facebook.com/tr/?id=..&ev=..&eid=.. so the audit can be tested with nothing leaving the machine. */
(function () {
  var ids = [];
  function send(ev, opts) {
    ids.forEach(function (id) {
      var u = 'https://www.facebook.com/tr/?id=' + encodeURIComponent(id) + '&ev=' + encodeURIComponent(ev) + '&r=' + Math.random();
      if (opts && opts.eventID) u += '&eid=' + encodeURIComponent(opts.eventID);
      new Image().src = u;
    });
  }
  function fbq(cmd, a, b, c) {
    if (cmd === 'init') { if (ids.indexOf(a) < 0) ids.push(a); }
    else if (cmd === 'track' || cmd === 'trackCustom') send(a, c);
  }
  var q = (window.fbq && window.fbq.q) || [];
  window.fbq = fbq;
  q.forEach(function (args) { fbq.apply(null, args); });
})();
