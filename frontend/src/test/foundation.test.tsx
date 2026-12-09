import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '@/app/ThemeProvider';
import { AppLayout } from '@/components/layout';
import {
  Button,
  Card,
  IconButton,
  Input,
  PostCard,
  UserAvatar,
} from '@/components/common';
import { THEME_TOKENS } from '@/styles/tokens';
import type { NavItem, PostData } from '@/types/common';

const TEST_NAV_ITEMS: NavItem[] = [
  { id: 'home', label: 'Home', to: '/', icon: 'home', end: true },
  { id: 'explore', label: 'Explore', to: '/explore', icon: 'explore' },
  { id: 'notifications', label: 'Notifications', to: '/notifications', icon: 'notifications', badgeCount: 3 },
];

const TEST_POST: PostData = {
  id: 'post-1',
  author: { id: 'u1', name: 'Test Author', profileTo: '/profile' },
  community: { id: 'c1', name: 'Ward 4 Forum', to: '/communities' },
  createdAtLabel: '2h',
  locationLabel: 'Dhulikhel Ward 4',
  visibility: 'public',
  content: 'Community water maintenance notice.',
  media: {
    type: 'image',
    url: 'https://example.com/photo.jpg',
    alt: 'Water pipe repair',
    variant: 'compact-left',
    categoryLabel: 'Civic & Water',
    headline: 'Morning Maintenance',
    summary: 'Supply resumes at 9 AM.',
  },
  likeCount: 10,
  commentCount: 2,
  shareCount: 1,
  isLiked: false,
  isSaved: false,
};

describe('Shared Frontend Foundation', () => {
  it('exports Warm Paper & Evergreen theme tokens', () => {
    expect(THEME_TOKENS.light.surface).toBe('#FCFAF2');
    expect(THEME_TOKENS.light.surfaceContainer).toBe('#FFFEF9');
    expect(THEME_TOKENS.light.primary).toBe('#1E3D33');
    expect(THEME_TOKENS.dark.surface).toBe('#131310');
    expect(THEME_TOKENS.dark.primary).toBe('#6EE7B7');
  });

  it('toggles light and dark theme class on documentElement', () => {
    document.documentElement.classList.remove('dark');
    window.localStorage.clear();

    render(
      <ThemeProvider>
        <MemoryRouter>
          <AppLayout topNavItems={TEST_NAV_ITEMS}>
            <div>Content</div>
          </AppLayout>
        </MemoryRouter>
      </ThemeProvider>,
    );

    expect(document.documentElement.classList.contains('dark')).toBe(false);
    const toggleBtn = screen.getByRole('button', { name: /switch to dark theme/i });
    fireEvent.click(toggleBtn);
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: /switch to light theme/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(false);
  });

  it('renders AppLayout with navigation, main content, and optional right sidebar', () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <AppLayout
            topNavItems={TEST_NAV_ITEMS}
            currentUser={{ id: 'u-1', name: 'Sita Gurung', location: 'Dhulikhel, Kavre' }}
            rightSidebar={<Card>Right Panel</Card>}
          >
            <div>Main Feed Slot</div>
          </AppLayout>
        </MemoryRouter>
      </ThemeProvider>,
    );

    expect(screen.getByText('Main Feed Slot')).toBeInTheDocument();
    expect(screen.getByText('Right Panel')).toBeInTheDocument();
    expect(screen.getByRole('complementary', { name: /left navigation/i })).toBeInTheDocument();
    expect(screen.getByRole('complementary', { name: /right sidebar/i })).toBeInTheDocument();

    // Verify responsive mobile navigation drawer opens and closes
    fireEvent.click(screen.getByRole('button', { name: /toggle navigation menu/i }));
    expect(screen.getByRole('complementary', { name: /mobile navigation/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /close navigation menu/i }));
    expect(screen.queryByRole('complementary', { name: /mobile navigation/i })).not.toBeInTheDocument();
  });

  it('renders UserAvatar fallback initials when no src is provided', () => {
    render(<UserAvatar name="Sita Gurung" online />);
    expect(screen.getByRole('img', { name: 'Sita Gurung' })).toHaveTextContent('SG');
    expect(screen.getByLabelText('Online')).toBeInTheDocument();
  });

  it('renders shared UI primitives (Card, Button, IconButton, Input)', () => {
    const onClick = vi.fn();
    render(
      <Card>
        <Button onClick={onClick}>Submit</Button>
        <IconButton icon="add" aria-label="Create" onClick={onClick} />
        <Input label="Search" placeholder="Type here..." />
      </Card>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Submit' }));
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));
    expect(onClick).toHaveBeenCalledTimes(2);
    expect(screen.getByPlaceholderText('Type here...')).toBeInTheDocument();
  });

  it('renders PostCard with author, content, media, actions, overflow menu, and comment form', () => {
    const onLike = vi.fn();
    const onSave = vi.fn();
    const onShare = vi.fn();
    const onCommentSubmit = vi.fn();
    const onReport = vi.fn();

    render(
      <MemoryRouter>
        <PostCard
          post={TEST_POST}
          onLike={onLike}
          onSave={onSave}
          onShare={onShare}
          onCommentSubmit={onCommentSubmit}
          overflowActions={[
            { id: 'report', label: 'Report Post', icon: 'flag', onSelect: onReport },
          ]}
        />
      </MemoryRouter>,
    );

    expect(screen.getByText('Test Author')).toBeInTheDocument();
    expect(screen.getByText('Ward 4 Forum')).toBeInTheDocument();
    expect(screen.getByText('Community water maintenance notice.')).toBeInTheDocument();
    expect(screen.getByText('Morning Maintenance')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /like · 10/i }));
    expect(onLike).toHaveBeenCalledWith(TEST_POST);

    fireEvent.click(screen.getByRole('button', { name: /save/i }));
    expect(onSave).toHaveBeenCalledWith(TEST_POST);

    fireEvent.click(screen.getByRole('button', { name: /share · 1/i }));
    expect(onShare).toHaveBeenCalledWith(TEST_POST);

    fireEvent.click(screen.getByRole('button', { name: 'Post options' }));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Report Post' }));
    expect(onReport).toHaveBeenCalledWith(TEST_POST);

    const commentInput = screen.getByLabelText('Write a comment');
    fireEvent.change(commentInput, { target: { value: 'Thanks for the update' } });
    fireEvent.submit(commentInput.closest('form')!);
    expect(onCommentSubmit).toHaveBeenCalledWith(TEST_POST, 'Thanks for the update');
  });
});
