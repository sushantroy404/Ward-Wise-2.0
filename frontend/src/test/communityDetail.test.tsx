import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '@/app/ThemeProvider';
import { TOP_NAV_ITEMS } from '@/app/navigation';
import { ROUTES } from '@/app/routes';
import { AppLayout } from '@/components/layout';
import {
  CommunitiesProvider,
  CommunityDetailPage,
  ConnectedCommunityDetailRightSidebar,
  communitiesMockAdapter,
  resetCommunitiesMockStore,
  type CommunitiesAdapter,
} from '@/features/communities';
import type { UserSummary } from '@/types/common';

const TEST_USER: UserSummary = {
  id: 'user-sita',
  name: 'Sita Gurung',
  subtitle: 'Nepal Community Member',
  isOnline: true,
};

function renderCommunityDetail(
  initialEntry: string,
  adapter: CommunitiesAdapter = communitiesMockAdapter,
) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={[initialEntry]}>
        <CommunitiesProvider adapter={adapter}>
          <AppLayout
            topNavItems={TOP_NAV_ITEMS}
            currentUser={TEST_USER}
            rightSidebar={<ConnectedCommunityDetailRightSidebar />}
          >
            <Routes>
              <Route
                path={ROUTES.communityDetail}
                element={<CommunityDetailPage currentUser={TEST_USER} />}
              />
              <Route path={ROUTES.communities} element={<div>Discovery Route</div>} />
              <Route path={ROUTES.events} element={<div>Events Route</div>} />
            </Routes>
          </AppLayout>
        </CommunitiesProvider>
      </MemoryRouter>
    </ThemeProvider>,
  );
}

describe('Generic Community Detail Feature (Phase 2)', () => {
  beforeEach(() => {
    resetCommunitiesMockStore();
  });

  it('renders data-driven community detail for multiple distinct slugs', async () => {
    const { unmount } = renderCommunityDetail('/communities/kathmandu-valley-updates');

    expect(screen.getByLabelText('Loading community')).toBeInTheDocument();

    expect(
      await screen.findByRole('heading', { name: 'Kathmandu Valley Updates' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Bagmati Province · Kathmandu, Lalitpur & Bhaktapur/i)).toBeInTheDocument();
    expect(screen.getByText(/Morning electric shuttle frequency/i)).toBeInTheDocument();
    expect(screen.getByLabelText('About this community')).toBeInTheDocument();
    expect(screen.getByLabelText('Admins and moderators')).toBeInTheDocument();
    expect(screen.getByLabelText('Community rules')).toBeInTheDocument();

    unmount();

    renderCommunityDetail('/communities/pokhara-phewa-conservation');
    expect(
      await screen.findByRole('heading', { name: 'Pokhara & Phewa Conservation' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Gandaki Province · Pokhara, Kaski/i)).toBeInTheDocument();
    expect(screen.getByText(/invasive water hyacinth/i)).toBeInTheDocument();
    expect(screen.queryByText(/Morning electric shuttle frequency/i)).not.toBeInTheDocument();
  });

  it('handles invalid slugs gracefully with a not-found state and discovery link', async () => {
    renderCommunityDetail('/communities/does-not-exist-999');

    expect(
      await screen.findByRole('heading', { name: 'Community not found' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/does-not-exist-999/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /back to communities/i })).toHaveAttribute(
      'href',
      ROUTES.communities,
    );
  });

  it('supports join, leave, and request-to-join membership actions', async () => {
    const { unmount } = renderCommunityDetail('/communities/pokhara-phewa-conservation');
    await screen.findByRole('heading', { name: 'Pokhara & Phewa Conservation' });

    fireEvent.click(
      screen.getByRole('button', { name: 'Join Community Pokhara & Phewa Conservation' }),
    );
    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: 'Leave Pokhara & Phewa Conservation' }),
      ).toHaveTextContent('Joined');
    });

    fireEvent.click(
      screen.getByRole('button', { name: 'Leave Pokhara & Phewa Conservation' }),
    );
    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: 'Join Community Pokhara & Phewa Conservation' }),
      ).toHaveTextContent('Join Community');
    });

    unmount();

    renderCommunityDetail('/communities/nepal-road-infrastructure');
    await screen.findByRole('heading', { name: 'Nepal Road & Infrastructure' });

    fireEvent.click(
      screen.getByRole('button', { name: 'Request to Join Nepal Road & Infrastructure' }),
    );
    await waitFor(() => {
      expect(
        screen.getByRole('button', {
          name: 'Cancel join request for Nepal Road & Infrastructure',
        }),
      ).toHaveTextContent('Request Pending');
    });
  });

  it('switches between Feed, Announcements, Members, and Events tabs and supports post interactions', async () => {
    renderCommunityDetail('/communities/kathmandu-valley-updates');
    await screen.findByRole('heading', { name: 'Kathmandu Valley Updates' });

    // Post interaction: like & comment
    const likeButtons = screen.getAllByRole('button', { name: /like ·/i });
    expect(likeButtons[0]).toHaveTextContent('Like · 64');
    fireEvent.click(likeButtons[0]);
    expect(likeButtons[0]).toHaveTextContent('Like · 65');

    // Submit a comment
    const commentInputs = screen.getAllByPlaceholderText('Write a comment...');
    fireEvent.change(commentInputs[0], { target: { value: 'Route 4 looks great today.' } });
    fireEvent.submit(commentInputs[0].closest('form')!);
    expect(screen.getByText('Route 4 looks great today.')).toBeInTheDocument();

    // Announcements tab
    fireEvent.click(screen.getByRole('tab', { name: /announcements/i }));
    expect(
      screen.getByText('Weekly Ward Waste Segregation Reminder'),
    ).toBeInTheDocument();
    expect(screen.getByText(/Posted by Suman Maharjan/i)).toBeInTheDocument();

    // Members tab
    fireEvent.click(screen.getByRole('tab', { name: /members/i }));
    expect(screen.getByRole('heading', { name: 'Members & Stewards' })).toBeInTheDocument();
    expect(screen.getByText('Admin')).toBeInTheDocument();
    expect(screen.getByText('Moderator')).toBeInTheDocument();
    expect(screen.getAllByText('Member').length).toBeGreaterThan(0);

    // Events tab
    fireEvent.click(screen.getByRole('tab', { name: /events/i }));
    expect(
      screen.getByText('Kathmandu Civic Tech & Transit Open Forum'),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /browse all events/i })).toHaveAttribute(
      'href',
      ROUTES.events,
    );
  });

  it('renders honest empty states across tabs for sparse communities', async () => {
    renderCommunityDetail('/communities/karnali-trail-climate-watch');
    await screen.findByRole('heading', { name: 'Karnali Trail & Climate Watch' });

    expect(screen.getByText('No posts in this community yet')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: /announcements/i }));
    expect(screen.getByText('No announcements yet')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: /events/i }));
    expect(screen.getByText('No upcoming community events')).toBeInTheDocument();
  });

  it('shows error state and recovers on retry', async () => {
    const fetchCommunityBySlug = vi
      .fn()
      .mockRejectedValueOnce(new Error('Failed to reach server'))
      .mockImplementationOnce((slug: string) => communitiesMockAdapter.fetchCommunityBySlug(slug));

    const flakyAdapter: CommunitiesAdapter = {
      ...communitiesMockAdapter,
      fetchCommunityBySlug,
    };

    renderCommunityDetail('/communities/dhulikhel-community', flakyAdapter);

    expect(await screen.findByRole('alert')).toHaveTextContent('Failed to reach server');
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));

    expect(
      await screen.findByRole('heading', { name: 'Dhulikhel Community' }),
    ).toBeInTheDocument();
  });
});
