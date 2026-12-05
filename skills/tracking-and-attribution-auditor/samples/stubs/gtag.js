/* Test stand-in for Google's gtag.js. NOT Google's code. It turns gtag() calls into requests shaped like
   https://region1.google-analytics.com/g/collect?v=2&tid=..&en=.. so nothing leaves the machine in the test. */
(function () {
  var ids = [];
  function send(en) {
    ids.forEach(function (id) {
      new Image().src = 'https://region1.google-analytics.com/g/collect?v=2&tid=' + encodeURIComponent(id) +
        '&en=' + encodeURIComponent(en) + '&dl=' + encodeURIComponent(location.href) + '&_r=' + Math.random();
    });
  }
  function handle(args) {
    if (args[0] === 'config' && /^G-/.test(args[1])) { ids.push(args[1]); send('page_view'); }
    else if (args[0] === 'event') send(args[1]);
  }
  var dl = window.dataLayer = window.dataLayer || [];
  dl.forEach(function (a) { handle(a); });
  dl.push = function () {
    for (var i = 0; i < arguments.length; i++) handle(arguments[i]);
    return Array.prototype.push.apply(dl, arguments);
  };
})();
