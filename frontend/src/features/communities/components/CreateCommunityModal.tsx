import { useEffect, useState, type FormEvent } from 'react';
import { Button, Card, IconButton, Input } from '@/components/common';
import {
  COMMUNITY_CATEGORY_LABELS,
  NEPAL_PROVINCES,
  type CommunityAccessType,
  type CommunityCategory,
  type CreateCommunityInput,
} from '../types';

export interface CreateCommunityModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (input: CreateCommunityInput) => Promise<void>;
}

interface FormErrors {
  name?: string;
  description?: string;
  locationLabel?: string;
}

export function CreateCommunityModal({
  isOpen,
  onClose,
  onCreate,
}: CreateCommunityModalProps) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<CommunityCategory>('local');
  const [province, setProvince] = useState<string>('Bagmati Province');
  const [locationLabel, setLocationLabel] = useState('');
  const [accessType, setAccessType] = useState<CommunityAccessType>('public');
  const [errors, setErrors] = useState<FormErrors>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const validate = (): boolean => {
    const nextErrors: FormErrors = {};
    if (name.trim().length < 3) {
      nextErrors.name = 'Community name must be at least 3 characters.';
    }
    if (description.trim().length < 10) {
      nextErrors.description = 'Description must be at least 10 characters.';
    }
    if (!locationLabel.trim()) {
      nextErrors.locationLabel = 'Please enter a municipality, district, or region.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await onCreate({
        name: name.trim(),
        description: description.trim(),
        category,
        province,
        locationLabel: locationLabel.trim(),
        accessType,
      });
      setName('');
      setDescription('');
      setLocationLabel('');
      setCategory('local');
      setProvince('Bagmati Province');
      setAccessType('public');
      setErrors({});
      onClose();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="create-community-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-md bg-black/45 backdrop-blur-xs"
    >
      <div aria-hidden="true" onClick={onClose} className="fixed inset-0" />

      <Card
        variant="elevated"
        padding="lg"
        className="relative z-10 w-full max-w-[540px] max-h-[90vh] overflow-y-auto subtle-scrollbar flex flex-col gap-md"
      >
        <div className="flex items-start justify-between gap-sm pb-sm border-b border-light-outline dark:border-dark-outline">
          <div>
            <h2
              id="create-community-title"
              className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface"
            >
              Create Community
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Start a local or interest-based group for citizens across Nepal.
            </p>
          </div>
          <IconButton
            icon="close"
            variant="ghost"
            size="sm"
            aria-label="Close create community dialog"
            onClick={onClose}
          />
        </div>

        <div className="p-sm rounded bg-light-primary-container/60 dark:bg-dark-primary-container/60 border border-light-outline dark:border-dark-outline font-body text-body-sm text-light-on-primary-container dark:text-dark-on-primary-container">
          Frontend prototype: new communities are stored in this browser session only and are not
          published to a backend server.
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-md" noValidate>
          <Input
            id="community-name-input"
            label="Community Name"
            shape="rounded"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              if (errors.name) setErrors((prev) => ({ ...prev, name: undefined }));
            }}
            placeholder="e.g. Lalitpur Heritage Walkers"
            error={errors.name}
            required
          />

          <div className="flex flex-col gap-xs">
            <label
              htmlFor="community-description-input"
              className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
            >
              Description
            </label>
            <textarea
              id="community-description-input"
              rows={3}
              value={description}
              onChange={(event) => {
                setDescription(event.target.value);
                if (errors.description) setErrors((prev) => ({ ...prev, description: undefined }));
              }}
              placeholder="What will members share or coordinate in this community?"
              aria-invalid={errors.description ? 'true' : undefined}
              className="w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline p-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface placeholder:text-light-on-surface-variant dark:placeholder:text-dark-on-surface-variant focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
            />
            {errors.description ? (
              <p className="font-body text-body-sm text-alert">{errors.description}</p>
            ) : null}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <div className="flex flex-col gap-xs">
              <label
                htmlFor="community-category-select"
                className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
              >
                Category
              </label>
              <select
                id="community-category-select"
                value={category}
                onChange={(event) => setCategory(event.target.value as CommunityCategory)}
                className="h-9 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
              >
                {(Object.entries(COMMUNITY_CATEGORY_LABELS) as Array<[CommunityCategory, string]>).map(
                  ([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ),
                )}
              </select>
            </div>

            <div className="flex flex-col gap-xs">
              <label
                htmlFor="community-province-select"
                className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
              >
                Province
              </label>
              <select
                id="community-province-select"
                value={province}
                onChange={(event) => setProvince(event.target.value)}
                className="h-9 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
              >
                {NEPAL_PROVINCES.map((prov) => (
                  <option key={prov} value={prov}>
                    {prov}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
            <Input
              id="community-location-input"
              label="Municipality / Location"
              shape="rounded"
              value={locationLabel}
              onChange={(event) => {
                setLocationLabel(event.target.value);
                if (errors.locationLabel) {
                  setErrors((prev) => ({ ...prev, locationLabel: undefined }));
                }
              }}
              placeholder="e.g. Patan, Lalitpur"
              error={errors.locationLabel}
              required
            />

            <div className="flex flex-col gap-xs">
              <label
                htmlFor="community-access-select"
                className="font-label text-label-md text-light-on-surface dark:text-dark-on-surface"
              >
                Access Type
              </label>
              <select
                id="community-access-select"
                value={accessType}
                onChange={(event) => setAccessType(event.target.value as CommunityAccessType)}
                className="h-9 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-body text-body-sm text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary"
              >
                <option value="public">Public (Anyone can join)</option>
                <option value="restricted">Restricted (Approval required)</option>
                <option value="private">Private (Invite / Request)</option>
              </select>
            </div>
          </div>

          <div className="flex items-center justify-end gap-sm pt-sm border-t border-light-outline dark:border-dark-outline">
            <Button type="button" variant="secondary" size="md" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" disabled={isSubmitting}>
              {isSubmitting ? 'Creating...' : 'Create Community'}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
