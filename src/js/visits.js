// Visits — what this reader has read, so that coming back is not starting again. It stays in their own browser and is sent nowhere.
const RB_VISITS = {
  KEY: 'rb-read',

  read() {
    try {
      const list = JSON.parse(localStorage.getItem(this.KEY) || '[]');
      return Array.isArray(list) ? list.filter(r => r && Number.isInteger(r.n)) : [];
    } catch (error) {
      return [];
    }
  },

  // A thread was opened. Returns what was kept of the visit before, or nothing. The site shows a saved copy that can be hours old, so
  // what counts is the last answer the reader was shown (seen), never the hour of the visit.
  // on: when a thread was opened that promises "This goes on tomorrow": the next part comes a day later, at about the same hour.
  note(number, title, count, seen, on) {
    const n = Number(number), list = this.read(), before = list.find(r => r.n === n);
    try {
      localStorage.setItem(this.KEY, JSON.stringify([{ n, t: title, c: count, seen, ...(on ? { on } : {}) }, ...list.filter(r => r.n !== n)].slice(0, 40)));
    } catch (error) { /* a browser that keeps nothing: every visit is the first */ }
    return before || null;
  },

  DAY: 864e5,

  // Of the threads this reader knows: which have new answers, which story goes on in a new thread, and which will? The newest first, three at most.
  // A story one liked was nowhere on the front page: with it, "something is waiting for me" went from 34 to 46 of 100, coming back +2.7 (followhere.py).
  wentOn(known, current, recent, now = Date.now()) {
    const byNumber = new Map(current.filter(Boolean).map(p => [Number(p.number), p]));
    const news = [];
    for (const r of known) {
      const next = recent.find(p => new RegExp('\\*Yesterday: #' + r.n + '\\*').test(p.body || '') && !known.some(k => k.n === Number(p.number)));
      if (next) news.push({ number: next.number, title: next.title, text: 'The story you read goes on.', at: Date.parse(next.timestamp) || 0 });
      const post = byNumber.get(r.n), more = post ? post.commentCount - r.c : 0, due = Date.parse(r.on) + this.DAY;
      const waits = !next && due > now ? `The next part comes ${new Date(due).toLocaleString([], { weekday: 'long' })} at about ${new Date(due).toLocaleString([], { hour: 'numeric' })}. It will be waiting for you here` : '';
      const told = more > 0 ? `${more} new ${more === 1 ? 'answer' : 'answers'} since you read it` : '';
      if (told || waits) news.push({ number: r.n, title: post ? post.title : r.t, text: [told, waits].filter(Boolean).join('. '), last: told && !waits ? post.lastWord : null, waits: !told, at: told ? Date.parse(post.lastWord) || 0 : due - this.DAY });
    }
    return news.sort((a, b) => b.at - a.at).slice(0, 3);
  },

  async news(recent) {
    const known = this.read();
    if (!known.length) return [];
    const current = await Promise.all(known.slice(0, 12).map(async r => {
      const post = await RB_DISCUSSIONS.findPostedLogPost(r.n);
      return post ? RB_DISCUSSIONS.shapePublishedPost(post) : null;
    }));
    // The next part of a story from yesterday may have slipped off the newest twenty: the story itself says where it goes on.
    const nexts = await Promise.all(known.slice(0, 12).filter(r => r.on && Date.parse(r.on) + this.DAY * 0.9 < Date.now()).map(async r => {
      const read = await RB_DISCUSSIONS.fetchDiscussion(r.n).catch(() => null);
      const to = read && (read.rawBody || read.body || '').match(/What happened next: (?:<[^>]*>)?#(\d+)/);
      const post = to && await RB_DISCUSSIONS.findPostedLogPost(Number(to[1]));
      return post ? { ...(await RB_DISCUSSIONS.shapePublishedPost(post)), body: `*Yesterday: #${r.n}*` } : null;
    }));
    return this.wentOn(known, current, [...recent, ...nexts.filter(Boolean)]);
  },

  // A thread is on screen: keep what the reader sees, mark what came since the last time, and lead to the first of it.
  opened(number, title, count, on) {
    const when = el => Date.parse(el.querySelector('time')?.getAttribute('datetime') || '') || 0;
    const answers = [...document.querySelectorAll('.discussion-comment')];
    const before = this.note(number, title, count, Math.max(0, ...answers.map(when)), on);
    if (!before) return;
    const fresh = answers.filter(el => when(el) > (before.seen || 0));
    fresh.forEach(el => {
      el.classList.add('discussion-comment--new');
      el.querySelector('time').insertAdjacentHTML('afterend', '<span class="new-since">new</span>');
    });
    const body = document.querySelector('.discussion-body');
    if (!fresh.length || !body) return;
    body.insertAdjacentHTML('beforebegin', `<button type="button" class="to-the-new">${fresh.length} new ${fresh.length === 1 ? 'answer' : 'answers'} since you were here. Go to the first</button>`);
    body.previousElementSibling.addEventListener('click', () => {
      // An answer may be folded away under "Show more replies"
      const target = fresh.find(el => el.offsetParent) || fresh[0].closest('.comment-thread')?.parentElement || fresh[0];
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }
};
