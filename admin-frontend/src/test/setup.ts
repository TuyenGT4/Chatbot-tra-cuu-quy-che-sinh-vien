import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// jsdom chưa hỗ trợ đầy đủ <dialog>: chỉ cần đổi thuộc tính `open` cho test
HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
HTMLDialogElement.prototype.close = function () { this.removeAttribute('open') }

Element.prototype.scrollIntoView = () => {} // jsdom không dựng bố cục

afterEach(() => {
  cleanup()
  sessionStorage.clear()
  window.location.hash = ''
  vi.unstubAllGlobals()
})
