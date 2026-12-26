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
  note(number, title, count, seen) {
    const n = Number(number), list = this.read(), before = list.find(r => r.n === n);
    try {
      localStorage.setItem(this.KEY, JSON.stringify([{ n, t: title, c: count, seen }, ...list.filter(r => r.n !== n)].slice(0, 40)));
    } catch (error) { /* a browser that keeps nothing: every visit is the first */ }
    return before || null;
  },

  // Of the threads this reader knows: which have new answers, and which story goes on in a new thread? The newest first, three at most.
  wentOn(known, current, recent) {
    const byNumber = new Map(current.filter(Boolean).map(p => [Number(p.number), p]));
    const news = [];
    for (const r of known) {
      const next = recent.find(p => new RegExp('\\*Yesterday: #' + r.n + '\\*').test(p.body || '') && !known.some(k => k.n === Number(p.number)));
      if (next) news.push({ number: next.number, title: next.title, text: 'The story you read goes on.', at: Date.parse(next.timestamp) || 0 });
      const post = byNumber.get(r.n), more = post ? post.commentCount - r.c : 0;
      if (more > 0) news.push({ number: r.n, title: post.title, text: `${more} new ${more === 1 ? 'answer' : 'answers'} since you read it`, last: post.lastWord, at: Date.parse(post.lastWord) || 0 });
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
    return this.wentOn(known, current, recent);
  },

  // A thread is on screen: keep what the reader sees, mark what came since the last time, and lead to the first of it.
  opened(number, title, count) {
    const when = el => Date.parse(el.querySelector('time')?.getAttribute('datetime') || '') || 0;
    const answers = [...document.querySelectorAll('.discussion-comment')];
    const before = this.note(number, title, count, Math.max(0, ...answers.map(when)));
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
