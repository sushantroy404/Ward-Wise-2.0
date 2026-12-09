import { useState, type FormEvent } from 'react';
import { Button, Card, Input, UserAvatar } from '@/components/common';
import { cn } from '@/lib/cn';
import type { ProfileTab, UpdateProfileInput, UserProfile } from '../types';

export interface ProfileHeaderProps {
  profile: UserProfile;
  activeTab: ProfileTab;
  onTabChange: (tab: ProfileTab) => void;
  onToggleFollow: () => void;
  onUpdateProfile: (input: UpdateProfileInput) => void;
}

const PROFILE_TABS: Array<{ id: ProfileTab; label: string }> = [
  { id: 'posts', label: 'Posts' },
  { id: 'about', label: 'About' },
  { id: 'communities', label: 'Communities' },
  { id: 'followers', label: 'Followers' },
  { id: 'saved', label: 'Saved' },
];

export function ProfileHeader({
  profile,
  activeTab,
  onTabChange,
  onToggleFollow,
  onUpdateProfile,
}: ProfileHeaderProps) {
  const [editing, setEditing] = useState(false);
  const [nameInput, setNameInput] = useState(profile.name);
  const [bioInput, setBioInput] = useState(profile.bio);
  const [locationInput, setLocationInput] = useState(profile.publicLocation ?? '');

  const openEditor = () => {
    setNameInput(profile.name);
    setBioInput(profile.bio);
    setLocationInput(profile.publicLocation ?? '');
    setEditing(true);
  };

  const handleSaveProfile = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onUpdateProfile({
      name: nameInput,
      bio: bioInput,
      publicLocation: locationInput,
    });
    setEditing(false);
  };

  const metadataLine = [
    profile.publicLocation,
    `${profile.followerCount} followers`,
    `${profile.followingCount} following`,
  ]
    .filter(Boolean)
    .join(' · ');

  return (
    <Card as="section" padding="none" className="overflow-hidden">
      {/* Cover Banner */}
      {profile.coverUrl ? (
        <img
          src={profile.coverUrl}
          alt={`${profile.name} profile cover`}
          className="w-full h-44 object-cover"
        />
      ) : (
        <div
          aria-label={`${profile.name} cover banner`}
          className="w-full h-44 bg-gradient-to-br from-light-primary-container via-light-surface-hover to-light-outline dark:from-dark-primary-container dark:via-dark-surface-hover dark:to-dark-outline"
        />
      )}

      {/* Avatar, Identity & Action */}
      <div className="p-lg flex flex-wrap items-end justify-between gap-md">
        <div className="flex items-end gap-md -mt-12 min-w-0">
          <div className="rounded-full ring-4 ring-light-surface-container dark:ring-dark-surface-container shadow-sm shrink-0">
            <UserAvatar name={profile.name} src={profile.avatarUrl} size="xl" />
          </div>
          <div className="pb-xs min-w-0">
            <div className="flex items-center gap-sm flex-wrap">
              <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface truncate">
                {profile.name}
              </h1>
              {profile.roleTag ? (
                <span className="px-sm py-0.5 rounded bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container font-label text-label-xs">
                  {profile.roleTag}
                </span>
              ) : null}
            </div>
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {metadataLine}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-sm">
          {profile.isOwnProfile ? (
            <Button
              type="button"
              variant="primary"
              size="md"
              onClick={editing ? () => setEditing(false) : openEditor}
              leftIcon={
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  edit
                </span>
              }
            >
              {editing ? 'Cancel Edit' : 'Edit Profile'}
            </Button>
          ) : (
            <Button
              type="button"
              variant={profile.isFollowing ? 'secondary' : 'primary'}
              size="md"
              onClick={onToggleFollow}
              leftIcon={
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  {profile.isFollowing ? 'check' : 'person_add'}
                </span>
              }
            >
              {profile.isFollowing ? 'Following' : 'Follow'}
            </Button>
          )}
        </div>
      </div>

      {/* Inline Profile Editor (own profile only, session state) */}
      {editing && profile.isOwnProfile ? (
        <form
          onSubmit={handleSaveProfile}
          className="px-lg pb-lg pt-sm border-t border-light-outline dark:border-dark-outline flex flex-col gap-sm bg-light-surface-hover/50 dark:bg-dark-surface-hover/50"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-sm">
            <Input
              id="profile-edit-name"
              label="Display name"
              shape="rounded"
              value={nameInput}
              onChange={(event) => setNameInput(event.target.value)}
              required
            />
            <Input
              id="profile-edit-location"
              label="Optional public city or district"
              shape="rounded"
              value={locationInput}
              onChange={(event) => setLocationInput(event.target.value)}
              placeholder="Optional (e.g., Dhulikhel, Kavre)"
            />
          </div>
          <div className="flex flex-col gap-xs">
            <label
              htmlFor="profile-edit-bio"
              className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
            >
              Bio
            </label>
            <textarea
              id="profile-edit-bio"
              rows={2}
              value={bioInput}
              onChange={(event) => setBioInput(event.target.value)}
              className="w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md py-sm font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
            />
          </div>
          <div className="flex items-center justify-end gap-sm">
            <Button type="button" variant="secondary" size="sm" onClick={() => setEditing(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Save Changes
            </Button>
          </div>
        </form>
      ) : null}

      {/* Profile Navigation Tabs */}
      <div
        className="px-lg pb-sm border-t border-light-outline dark:border-dark-outline pt-sm flex flex-wrap gap-xs"
        role="tablist"
        aria-label="Profile sections"
      >
        {PROFILE_TABS.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => onTabChange(tab.id)}
              className={cn(
                'px-md py-xs rounded font-label text-label-md transition-colors duration-state-change',
                isActive
                  ? 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container'
                  : 'text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-hover dark:hover:bg-dark-surface-hover',
              )}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
    </Card>
  );
}
