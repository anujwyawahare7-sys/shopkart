export const OPEN_CHAT_EVENT = 'shopkart:open-chat'

/** Opens the Kira chat widget, optionally sending `message` straight away. */
export const openChat = (message) => window.dispatchEvent(new CustomEvent(OPEN_CHAT_EVENT, { detail: { message } }))
