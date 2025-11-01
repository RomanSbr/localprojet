import { fireEvent, render } from '@testing-library/vue';
import { describe, expect, it, vi } from 'vitest';

import ChatPanel from '../ChatPanel.vue';

describe('ChatPanel', () => {
  it('emits send event when form submitted', async () => {
    const handler = vi.fn();
    const { getByPlaceholderText, getByText } = render(ChatPanel, {
      props: {
        messages: [],
        loading: false
      },
      attrs: {
        onSend: handler
      }
    });

    const textarea = getByPlaceholderText('Спроси ассистента…');
    await fireEvent.update(textarea, 'Hello AI');
    const button = getByText('Отправить');
    await fireEvent.click(button);

    expect(handler).toHaveBeenCalledWith('Hello AI');
  });
});
