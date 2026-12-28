/* PrivacyGuard 脱敏卫士 · 官网原型脚本
   原生 JavaScript，无任何第三方依赖。所有交互在页面不可用脚本时仍可阅读。 */
(function () {
  'use strict';

  var doc = document;
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* 导航：滚动后加投影线 */
  var nav = doc.querySelector('.nav');
  var syncNav = function () { if (nav) nav.classList.toggle('is-stuck', window.scrollY > 8); };
  window.addEventListener('scroll', syncNav, { passive: true });
  syncNav();

  /* 窄屏的「菜单」按钮：点开后导航链接竖排在顶栏下方（.nav.is-open）。
     点了链接、点了顶栏以外的地方、按 Esc、焦点离开顶栏、窗口变宽到放得下链接时，都收起 */
  var navToggle = nav && nav.querySelector('.nav-toggle');
  var navLinks = nav && nav.querySelector('.nav-links');
  if (navToggle && navLinks) {
    var navToggleText = navToggle.querySelector('.nav-toggle-text');
    var menuOpen = function () { return nav.classList.contains('is-open'); };
    var setMenu = function (open) {
      nav.classList.toggle('is-open', open);
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      navToggle.setAttribute('aria-label', open ? '关闭菜单' : '打开菜单');
      navToggleText.textContent = open ? '关闭' : '菜单';
    };
    navToggle.addEventListener('click', function (event) {
      var open = !menuOpen();
      setMenu(open);
      /* 用键盘打开时焦点直接进到菜单的第一项：菜单在 DOM 里排在按钮前面，按 Tab 过不去 */
      if (open && event.detail === 0) {
        var first = navLinks.querySelector('a');
        if (first) first.focus();
      }
    });
    navLinks.addEventListener('click', function (event) { if (event.target.closest('a')) setMenu(false); });
    doc.addEventListener('click', function (event) {
      if (menuOpen() && !event.target.closest('.nav')) setMenu(false);
    });
    doc.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && menuOpen()) { setMenu(false); navToggle.focus(); }
    });
    nav.addEventListener('focusout', function (event) {
      if (menuOpen() && !nav.contains(event.relatedTarget)) setMenu(false);
    });
    var wideScreen = window.matchMedia('(min-width: 921px)');
    var onWidthChange = function () { if (wideScreen.matches) setMenu(false); };
    if (wideScreen.addEventListener) wideScreen.addEventListener('change', onWidthChange);
    else wideScreen.addListener(onWidthChange);
  }

  /* 进入视口时淡入 */
  var revealItems = doc.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduceMotion) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-in');
        observer.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
    revealItems.forEach(function (el) { observer.observe(el); });
  } else {
    revealItems.forEach(function (el) { el.classList.add('is-in'); });
  }

  /* 脱敏前后对比：拖动（鼠标 / 触摸）与键盘均可控制 */
  doc.querySelectorAll('.ba').forEach(function (ba) {
    var range = ba.querySelector('input[type="range"]');
    var active = false;
    var setRatio = function (ratio) {
      ratio = Math.min(1, Math.max(0, ratio));
      ba.style.setProperty('--pos', (ratio * 100).toFixed(2) + '%');
      if (range) range.value = String(Math.round(ratio * 100));
    };
    var fromPointer = function (event) {
      var rect = ba.getBoundingClientRect();
      setRatio((event.clientX - rect.left) / rect.width);
    };
    ba.addEventListener('pointerdown', function (event) {
      if (event.button !== 0) return;
      active = true;
      try { ba.setPointerCapture(event.pointerId); } catch (err) { /* 部分浏览器不支持 */ }
      fromPointer(event);
      event.preventDefault();
    });
    ba.addEventListener('pointermove', function (event) { if (active) fromPointer(event); });
    ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(function (type) {
      ba.addEventListener(type, function () { active = false; });
    });
    if (range) range.addEventListener('input', function () { setRatio(Number(range.value) / 100); });
  });

  /* 对比页切换 */
  doc.querySelectorAll('[data-ba-tabs]').forEach(function (group) {
    var tabs = Array.prototype.slice.call(group.querySelectorAll('[role="tab"]'));
    var select = function (current) {
      tabs.forEach(function (tab) {
        var on = tab === current;
        tab.setAttribute('aria-selected', on ? 'true' : 'false');
        tab.tabIndex = on ? 0 : -1;
        var panel = doc.getElementById(tab.getAttribute('aria-controls'));
        if (panel) panel.hidden = !on;
      });
      current.focus();
    };
    tabs.forEach(function (tab, index) {
      tab.addEventListener('click', function () { select(tab); });
      tab.addEventListener('keydown', function (event) {
        if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
        event.preventDefault();
        select(tabs[(index + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]);
      });
    });
  });

  /* 示例文书：悬停或聚焦图例时高亮同类信息；点一下固定，再点取消（触屏没有悬停，只能靠点选） */
  var sheet = doc.querySelector('.sheet');
  if (sheet) {
    var chips = doc.querySelectorAll('.sheet-legend [data-mark]');
    var pinned = null;
    var render = function (hoverKind) {
      var active = hoverKind || pinned;
      sheet.querySelectorAll('mark[data-kind]').forEach(function (item) {
        item.classList.toggle('is-hot', item.getAttribute('data-kind') === active);
      });
      chips.forEach(function (chip) {
        var kind = chip.getAttribute('data-mark');
        chip.classList.toggle('is-hot', kind === active);
        // 让辅助技术知道哪一个是“已按下”的开关
        chip.setAttribute('aria-pressed', kind === pinned ? 'true' : 'false');
      });
    };
    chips.forEach(function (chip) {
      var kind = chip.getAttribute('data-mark');
      chip.addEventListener('mouseenter', function () { render(kind); });
      chip.addEventListener('mouseleave', function () { render(null); });
      chip.addEventListener('focus', function () { render(kind); });
      chip.addEventListener('blur', function () { render(null); });
      chip.addEventListener('click', function () {
        pinned = pinned === kind ? null : kind;
        render(null);
      });
    });
    render(null);
  }

  /* 复制 SHA-256 */
  doc.querySelectorAll('[data-copy]').forEach(function (button) {
    button.addEventListener('click', function () {
      var text = button.getAttribute('data-copy') || '';
      var label = button.querySelector('span');
      var feedback = function (ok) {
        if (!label) return;
        var original = label.textContent;
        label.textContent = ok ? '已复制' : '复制失败';
        window.setTimeout(function () { label.textContent = original; }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { feedback(true); }, function () { feedback(false); });
      } else {
        feedback(false);
      }
    });
  });

  /* 首屏：窗口底栏的进度条演示一遍“扫描 → 完成”。界面示意：样式照软件里的做，完成后的提示是软件里的原话。
     不用脚本、或系统设了“减少动态效果”时，直接停在完成状态 */
  var progress = doc.querySelector('[data-progress]');
  if (progress && !reduceMotion) {
    var chunk = progress.querySelector('.hero-bar-chunk');
    var progressText = progress.querySelector('[data-progress-text]');
    var progressLabel = progress.querySelector('[data-progress-label]');
    var progressRole = progress.querySelector('[role="progressbar"]');
    var paint = function (value) {
      var done = value >= 100;
      chunk.style.width = value + '%';
      progressText.textContent = Math.round(value) + '%';
      progressLabel.textContent = done ? '扫描完成！' : '脱敏进度';
      progress.classList.toggle('is-running', !done);
      progress.classList.toggle('is-done', done);
      progressRole.setAttribute('aria-valuenow', String(Math.round(value)));
    };
    var runProgress = function () {
      var start = Date.now();
      var duration = 1600;
      var tick = function () {
        var ratio = Math.min(1, (Date.now() - start) / duration);
        // 先快、中段慢、末尾走完，接近真实扫描的节奏
        var eased = ratio < .85 ? ratio * 1.12 : 0.952 + (ratio - .85) / .15 * .048;
        paint(Math.min(100, eased * 100));
        if (ratio < 1) window.requestAnimationFrame(tick);
      };
      paint(0);
      tick();
    };
    // 脚本一执行就先归零：页面里写的是完成状态（不用脚本时直接可读），不归零会先闪一下 100% 再清空
    paint(0);
    // 等首屏加载完再演，不与主图、按钮抢时间
    window.addEventListener('load', function () { window.setTimeout(runProgress, 500); });
  }

  /* 遮罩颜色（黑 / 白 / 自选）的单选按钮组：首屏和「01 · 眼见为实」各有一张，样子相同、各选各的。
     点选或用方向键切换，选中项和卡片里那句说明跟着变，再由 show 换图 */
  var MASK_NOTES = {
    black: '黑色遮罩：一眼看得出哪里处理过。',
    white: '白色遮罩：盖住的地方像没写过。',
    custom: '自选颜色：常用八色，也能输入色值或全屏取色。'
  };
  var maskPicker = function (group, show) {
    var buttons = Array.prototype.slice.call(group.querySelectorAll('[role="radio"]'));
    var note = group.querySelector('[data-mask-note]');
    var select = function (key, focus) {
      buttons.forEach(function (button) {
        var on = button.getAttribute('data-mask') === key;
        button.setAttribute('aria-checked', on ? 'true' : 'false');
        button.tabIndex = on ? 0 : -1;
        if (on && focus) button.focus();
      });
      if (note) note.textContent = MASK_NOTES[key];
      show(key);
    };
    buttons.forEach(function (button, index) {
      button.addEventListener('click', function () { select(button.getAttribute('data-mask'), false); });
      button.addEventListener('keydown', function (event) {
        var delta = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1
          : event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? -1 : 0;
        if (!delta) return;
        event.preventDefault();
        select(buttons[(index + delta + buttons.length) % buttons.length].getAttribute('data-mask'), true);
      });
    });
  };

  /* 首屏：遮罩颜色（黑 / 白 / 自选）。三张图都是软件实拍，点选后主图换成对应的一张 */
  var heroImage = doc.querySelector('[data-hero-img]');
  var heroColors = doc.querySelector('[data-mask-picker="hero"]');
  if (heroImage && heroColors) {
    var heroMasks = {
      black: {
        src: 'assets/img/hero-pdf.webp',
        alt: '脱敏卫士软件界面：一份虚构的民事起诉状中，姓名和单位名被替换成“张某”“李某甲”“某某建筑工程有限公司”，出生日期、住址、身份证号和手机号被黑色遮盖'
      },
      white: {
        src: 'assets/img/hero-pdf-white.webp',
        alt: '同一份虚构起诉状改用白色遮罩：出生日期、住址、证件号、联系方式所在的位置变成空白，替换文字“张某”等直接显示在纸面上'
      },
      custom: {
        src: 'assets/img/hero-pdf-custom.webp',
        alt: '同一份虚构起诉状改用自选的深蓝色遮罩：遮盖块是深蓝色，上面的替换文字是白色'
      }
    };
    maskPicker(heroColors, function (key) {
      var mask = heroMasks[key];
      if (!mask) return;
      // 新图解码完之前先把旧图压淡，避免闪一下旧画面
      heroImage.classList.add('is-swapping');
      var settle = function () { heroImage.classList.remove('is-swapping'); };
      heroImage.src = mask.src;
      if (heroImage.decode) heroImage.decode().then(settle, settle);
      else window.setTimeout(settle, 260);
      heroImage.alt = mask.alt;
    });
    // 另外两张图等页面加载完再预加载，不拖慢首屏
    window.addEventListener('load', function () {
      Object.keys(heroMasks).forEach(function (key) { var image = new Image(); image.src = heroMasks[key].src; });
    });
  }

  /* 01 · 眼见为实：同一张「遮罩颜色」卡，换的是「脱敏后」一侧。
     两页 × 三种颜色都是软件实际导出的结果：黑色写在图片自己的 src / alt 里，
     另外两种颜色的地址和说明写在 data-white / data-custom 和对应的 -alt 上 */
  var baColors = doc.querySelector('[data-mask-picker="ba"]');
  var baWrap = doc.querySelector('[data-ba-tabs]');
  var baAfters = Array.prototype.map.call(doc.querySelectorAll('.ba-after img'), function (image) {
    return { image: image, black: { src: image.getAttribute('src'), alt: image.alt } };
  });
  if (baColors && baWrap && baAfters.length) {
    var variantOf = function (after, key) {
      return key === 'black' ? after.black
        : { src: after.image.getAttribute('data-' + key), alt: after.image.getAttribute('data-' + key + '-alt') };
    };
    var selected = 'black';
    maskPicker(baColors, function (key) {
      selected = key;
      baAfters.forEach(function (after) {
        var variant = variantOf(after, key);
        if (!variant.src || after.image.getAttribute('src') === variant.src) return;
        // 新图取回来再换上去，「脱敏后」一侧不会闪回原来的样子
        var preload = new Image();
        preload.onload = preload.onerror = function () {
          // 等图的时候又点了别的颜色：这一张已经过期，不换
          if (selected !== key) return;
          after.image.src = variant.src;
          after.image.alt = variant.alt || after.image.alt;
        };
        preload.src = variant.src;
      });
    });
    // 快到这个区块时（离视口 200 像素以内）先把另外四种颜色的图取回来，点选时就是现成的；不往下看就不下载
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries, watcher) {
        if (!entries.some(function (entry) { return entry.isIntersecting; })) return;
        watcher.disconnect();
        baAfters.forEach(function (after) {
          ['white', 'custom'].forEach(function (key) { var image = new Image(); image.src = variantOf(after, key).src; });
        });
      }, { rootMargin: '200px' }).observe(baWrap);
    }
  }

  /* 画框识别演示：在实拍画面上重演“画一个框 → 确认 → 全文处理完成”。
     进入视口才播放，循环，可暂停；鼠标停在画面上时暂停，方便看清确认窗口。
     系统设了“减少动态效果”时不自动播放，停在最后一帧（处理结果） */
  doc.querySelectorAll('[data-stage]').forEach(function (wrap) {
    var scene = wrap.querySelector('.stage-scene');
    var box = wrap.querySelector('.stage-box');
    var cursor = wrap.querySelector('.stage-cursor');
    var toggle = wrap.querySelector('[data-stage-toggle]');
    if (!scene || !box || !cursor || !toggle) return;
    // 名字方框在画面里的位置（%）：写在 .stage-line 的自定义属性上，由 build_assets.py 按实拍算出
    var css = window.getComputedStyle(wrap.querySelector('.stage-line'));
    var percent = function (name) { return parseFloat(css.getPropertyValue(name)) || 0; };
    var x0 = percent('--x0'), y0 = percent('--y0'), x1 = percent('--x1'), y1 = percent('--y1');
    var duration = 9800;
    var ease = function (ratio) { return ratio < .5 ? 4 * ratio * ratio * ratio : 1 - Math.pow(-2 * ratio + 2, 3) / 2; };
    var between = function (time, start, end) { return Math.min(1, Math.max(0, (time - start) / (end - start))); };
    // 属性和样式只在值变化时写，避免每一帧都碰 DOM
    var state = {};
    var set = function (name, value) {
      if (state[name] === value) return;
      state[name] = value;
      wrap.setAttribute('data-' + name, String(value));
      if (name !== 'step') return;
      Array.prototype.forEach.call(wrap.querySelectorAll('[data-cap]'), function (cap) {
        cap.classList.toggle('is-on', cap.getAttribute('data-cap') === String(value));
      });
    };
    var put = function (el, prop, name, value) {
      if (state[name] === value) return;
      state[name] = value;
      el.style[prop] = value;
    };
    var render = function (time) {
      if (time < 2400) {
        // 第 1 步：光标移到名字左上角 → 按下 → 拖到右下角，红框跟着长大 → 停一下
        set('step', 1);
        set('p2', 0);
        var px, py, w = 0, h = 0;
        if (time < 600) {
          var move = 1 - Math.pow(1 - time / 600, 3);
          px = x1 + (x0 - x1) * move;
          py = y1 + (y0 - y1) * move;
        } else if (time >= 760) {
          var drag = ease(between(time, 760, 1760));
          px = x0 + (x1 - x0) * drag;
          py = y0 + (y1 - y0) * drag;
          w = (x1 - x0) * drag;
          h = (y1 - y0) * drag;
        } else {
          px = x0;
          py = y0;
        }
        // 按下之前不画框（宽高为 0 的边框会显示成一个红点）
        put(box, 'opacity', 'bo', w > 0 ? '1' : '0');
        put(box, 'width', 'bw', w + '%');
        put(box, 'height', 'bh', h + '%');
        put(cursor, 'left', 'cx', px + '%');
        put(cursor, 'top', 'cy', py + '%');
      } else if (time < 5700) {
        // 第 2 步：确认窗口弹出 → 勾选全文 → 输入替换文字
        set('step', 2);
        set('p2', 0);
        set('frame', time < 3300 ? 0 : time < 3750 ? 1 : time < 4100 ? 2 : 3);
      } else {
        // 第 3 步：窗口收起，框住的位置变成遮盖块；第 2 页的同一处随后出现
        set('step', 3);
        set('p2', time >= 6500 ? 1 : 0);
      }
    };
    // 定格：给 .stage-wrap 加 data-stage-time="毫秒" 就停在这一帧（出截图、写文档配图用），去掉后接着播放
    var frameTime = function () {
      var fixed = parseFloat(wrap.getAttribute('data-stage-time'));
      return isFinite(fixed) ? fixed : elapsed % duration;
    };
    if ('MutationObserver' in window) new MutationObserver(function () { render(frameTime()); })
      .observe(wrap, { attributes: true, attributeFilter: ['data-stage-time'] });
    var playing = false, inView = false, hovering = false, userPaused = reduceMotion;
    var elapsed = 0, last = 0, frame = 0;
    var toggleLabel = toggle.querySelector('span');
    var toggleIcon = toggle.querySelector('use');
    var syncButton = function () {
      toggleLabel.textContent = playing ? '暂停演示' : '播放演示';
      toggleIcon.setAttribute('href', playing ? '#i-pause' : '#i-play');
    };
    var loop = function (now) {
      if (last) elapsed += now - last;
      last = now;
      render(frameTime());
      frame = window.requestAnimationFrame(loop);
    };
    var sync = function () {
      // 标签页切到后台时停下（后台不出动画帧），回来接着走，不会一下跳到别处
      var should = inView && !document.hidden && !userPaused && !hovering;
      if (should === playing) return;
      playing = should;
      if (playing) {
        last = 0;
        frame = window.requestAnimationFrame(loop);
      } else {
        window.cancelAnimationFrame(frame);
        last = 0;
      }
      syncButton();
    };
    // 点按钮时鼠标已经离开画面（悬停暂停已解除），所以这里一定是“没在播放 → 反转暂停状态”
    toggle.addEventListener('click', function () {
      userPaused = !userPaused;
      sync();
    });
    scene.addEventListener('mouseenter', function () { hovering = true; sync(); });
    scene.addEventListener('mouseleave', function () { hovering = false; sync(); });
    doc.addEventListener('visibilitychange', sync);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) { inView = entry.isIntersecting; });
        sync();
      }, { threshold: 0.25 }).observe(wrap);
    } else {
      inView = true;
    }
    // 没开始播放之前（还没滚到、或系统要求减少动态效果）停在最后一帧：处理结果照常可见
    render(duration - 1);
    syncButton();
    sync();
  });

  /* 静态下载地址与校验值由同一次构建写入，不在访问时拼接不同版本。 */
  var proof = doc.querySelector('.proof');
  var timeline = doc.querySelector('.timeline');
  if (proof && timeline) {
    doc.querySelectorAll('.proof, [data-comparison]').forEach(function (demo) {
      var selectDemo = function (state) {
        demo.querySelectorAll('[data-show]').forEach(function (el) {
          el.setAttribute('aria-pressed', String(el.dataset.show === state));
        });
        demo.querySelectorAll('[data-state]').forEach(function (item) {
          item.hidden = item.dataset.state !== state;
        });
      };
      selectDemo(demo.dataset.comparison || 'after');
      demo.querySelectorAll('[data-show]').forEach(function (el) {
        el.addEventListener('click', function () { selectDemo(el.dataset.show); });
      });
    });
    var filters = doc.querySelectorAll('[data-filter]');
    var selectFilter = function (key) {
      var count = 0;
      filters.forEach(function (el) { el.setAttribute('aria-pressed', String(el.dataset.filter === key)); });
      timeline.querySelectorAll('[data-kind]').forEach(function (item) {
        item.hidden = key !== 'all' && item.dataset.kind !== key;
        if (!item.hidden) count += 1;
      });
      doc.getElementById('filter-status').textContent = '正在显示 ' + count + ' 条记录';
    };
    filters.forEach(function (el) {
      el.addEventListener('click', function () { selectFilter(el.dataset.filter); });
    });
    var revealTarget = function () {
      var target = doc.getElementById(location.hash.slice(1));
      if (target && timeline.contains(target) && target.hidden) {
        selectFilter('all');
        target.scrollIntoView();
      }
    };
    window.addEventListener('hashchange', revealTarget);
    doc.querySelector('[data-rel="latest-anchor"]').addEventListener('click', function () { selectFilter('all'); });
    proof.querySelector('a').addEventListener('click', function () { selectFilter('all'); });
  }
})();
