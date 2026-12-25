// Small helpers that work without Discord, so we can test them on their own.

const FENCE = '`'.repeat(3);

// Splits a long answer into parts that fit in Discord messages.
// If a split lands inside a code block, it closes the block and opens it again.
export function splitMessage(text, limit = 1900) {
  const parts = [];
  let rest = text.trim();
  let reopen = '';

  while (rest) {
    let part = reopen + rest;
    if (part.length <= limit) { parts.push(part); break; }

    const room = limit - FENCE.length - 1; // leaves space to close a code block
    let cut = part.lastIndexOf('\n', room);
    if (cut < room / 2) cut = part.lastIndexOf(' ', room);
    if (cut < room / 2) cut = room;

    rest = part.slice(cut).replace(/^(\n| )/, "");
    part = part.slice(0, cut);

    const fences = part.split('\n').filter((line) => line.trimStart().startsWith(FENCE));
    const isOpen = fences.length % 2 === 1;
    reopen = isOpen ? fences.at(-1).trim().slice(0, 30) + '\n' : '';
    parts.push(isOpen ? `${part}\n${FENCE}` : part);
  }
  return parts;
}

// Returns how many seconds a person still has to wait. 0 means they can ask now.
export function createCooldown(seconds = 10) {
  const lastUsed = new Map();
  return (userId, now = Date.now()) => {
    for (const [id, time] of lastUsed) if (now - time >= seconds * 1000) lastUsed.delete(id);
    if (lastUsed.has(userId)) return Math.ceil((seconds * 1000 - (now - lastUsed.get(userId))) / 1000);
    lastUsed.set(userId, now);
    return 0;
  };
}

// Remembers the last few messages in each channel and forgets old chats.
export function createMemory({ maxMessages = 8, maxChannels = 500, minutes = 30 } = {}) {
  const chats = new Map();
  return {
    get(channelId, now = Date.now()) {
      const chat = chats.get(channelId);
      if (!chat || now - chat.time > minutes * 60_000) { chats.delete(channelId); return []; }
      return chat.messages;
    },
    add(channelId, question, answer, now = Date.now()) {
      const messages = [...this.get(channelId, now), { role: 'user', text: question }, { role: 'model', text: answer }];
      chats.delete(channelId);
      chats.set(channelId, { time: now, messages: messages.slice(-maxMessages) });
      if (chats.size > maxChannels) chats.delete(chats.keys().next().value);
    },
    clear(channelId) { chats.delete(channelId); },
  };
}
