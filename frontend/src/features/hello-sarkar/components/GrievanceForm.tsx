import React, { useState } from 'react';
import { GrievanceFormData, GrievanceFormErrors, AttachedEvidence } from '../types';
import { EvidenceAttachmentCard } from './EvidenceAttachmentCard';
import { GrievanceActionFooter } from './GrievanceActionFooter';

export interface GrievanceFormProps {
  categories: string[];
  authoritySuggestions: string[];
  initialValues: GrievanceFormData;
  evidence: AttachedEvidence;
  onSaveDraft: (data: GrievanceFormData) => void;
  onProceedToPortal: (data: GrievanceFormData) => void;
}

export const GrievanceForm: React.FC<GrievanceFormProps> = ({
  categories,
  authoritySuggestions,
  initialValues,
  evidence,
  onSaveDraft,
  onProceedToPortal,
}) => {
  const [formData, setFormData] = useState<GrievanceFormData>(initialValues);
  const [errors, setErrors] = useState<GrievanceFormErrors>({});
  const [saveSuccessMessage, setSaveSuccessMessage] = useState<string | null>(null);

  const validateForm = (): boolean => {
    const newErrors: GrievanceFormErrors = {};

    if (!formData.category.trim()) {
      newErrors.category = 'Please select a grievance category.';
    }
    if (!formData.authority.trim()) {
      newErrors.authority = 'Relevant authority / office is required.';
    }
    if (!formData.province.trim()) {
      newErrors.province = 'Province is required.';
    }
    if (!formData.districtMunicipality.trim()) {
      newErrors.districtMunicipality = 'District and municipality are required.';
    }
    if (!formData.ward.trim()) {
      newErrors.ward = 'Ward number is required.';
    }
    if (!formData.description.trim()) {
      newErrors.description = 'Complaint description cannot be empty.';
    } else if (formData.description.trim().length < 20) {
      newErrors.description = 'Description should be at least 20 characters for clear resolution.';
    }
    if (!formData.consentChecked) {
      newErrors.consentChecked = 'You must review and check the confirmation to proceed.';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleInputChange = (
    field: keyof GrievanceFormData,
    value: string | boolean
  ) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
    // Clear field-level error as user edits
    if (errors[field]) {
      setErrors((prev) => ({
        ...prev,
        [field]: undefined,
      }));
    }
    setSaveSuccessMessage(null);
  };

  const handleSaveDraftClick = () => {
    onSaveDraft(formData);
    setSaveSuccessMessage(
      'Demonstration draft saved locally. No external submission has occurred.'
    );
  };

  const handleProceedClick = () => {
    if (validateForm()) {
      onProceedToPortal(formData);
    }
  };

  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg">
      <form onSubmit={(e) => e.preventDefault()} className="flex flex-col gap-md">
        {saveSuccessMessage && (
          <div className="p-sm rounded bg-light-primary-container text-light-on-primary-container border border-light-primary/20 flex items-center gap-xs font-body text-body-sm">
            <span className="material-symbols-outlined text-[18px]">check_circle</span>
            <span>{saveSuccessMessage}</span>
          </div>
        )}

        {/* Row 1: Category & Authority */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-md">
          <label className="flex flex-col gap-xs">
            <span className="font-label text-label-md text-light-on-surface">
              Grievance Category <span className="text-alert">*</span>
            </span>
            <select
              value={formData.category}
              onChange={(e) => handleInputChange('category', e.target.value)}
              className="h-10 rounded bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
            >
              {categories.map((cat, idx) => (
                <option key={idx} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
            {errors.category && (
              <span className="font-label text-label-xs text-alert">{errors.category}</span>
            )}
          </label>

          <label className="flex flex-col gap-xs">
            <span className="font-label text-label-md text-light-on-surface">
              Relevant Authority / Office <span className="text-alert">*</span>
            </span>
            <input
              type="text"
              list="authority-suggestions"
              value={formData.authority}
              onChange={(e) => handleInputChange('authority', e.target.value)}
              placeholder="e.g. Department of Roads / Dhulikhel Municipality"
              className="h-10 rounded bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
            />
            <datalist id="authority-suggestions">
              {authoritySuggestions.map((auth, idx) => (
                <option key={idx} value={auth} />
              ))}
            </datalist>
            {errors.authority && (
              <span className="font-label text-label-xs text-alert">{errors.authority}</span>
            )}
          </label>
        </div>

        {/* Row 2: Province, District/Municipality, Ward */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-md">
          <label className="flex flex-col gap-xs">
            <span className="font-label text-label-md text-light-on-surface">
              Province <span className="text-alert">*</span>
            </span>
            <input
              type="text"
              value={formData.province}
              onChange={(e) => handleInputChange('province', e.target.value)}
              className="h-10 rounded bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
            />
            {errors.province && (
              <span className="font-label text-label-xs text-alert">{errors.province}</span>
            )}
          </label>

          <label className="flex flex-col gap-xs">
            <span className="font-label text-label-md text-light-on-surface">
              District &amp; Municipality <span className="text-alert">*</span>
            </span>
            <input
              type="text"
              value={formData.districtMunicipality}
              onChange={(e) => handleInputChange('districtMunicipality', e.target.value)}
              className="h-10 rounded bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
            />
            {errors.districtMunicipality && (
              <span className="font-label text-label-xs text-alert">
                {errors.districtMunicipality}
              </span>
            )}
          </label>

          <label className="flex flex-col gap-xs">
            <span className="font-label text-label-md text-light-on-surface">
              Ward <span className="text-alert">*</span>
            </span>
            <input
              type="text"
              value={formData.ward}
              onChange={(e) => handleInputChange('ward', e.target.value)}
              className="h-10 rounded bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
            />
            {errors.ward && (
              <span className="font-label text-label-xs text-alert">{errors.ward}</span>
            )}
          </label>
        </div>

        {/* Row 3: Complaint Description */}
        <label className="flex flex-col gap-xs">
          <div className="flex items-center justify-between">
            <span className="font-label text-label-md text-light-on-surface">
              Complaint Description <span className="text-alert">*</span>
            </span>
            <span className="font-label text-label-xs text-light-on-surface-variant">
              {formData.description.length} characters
            </span>
          </div>
          <textarea
            rows={4}
            value={formData.description}
            onChange={(e) => handleInputChange('description', e.target.value)}
            className="rounded bg-light-surface-hover border border-light-outline p-md font-body text-body-sm text-light-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary"
          />
          {errors.description && (
            <span className="font-label text-label-xs text-alert">{errors.description}</span>
          )}
        </label>

        {/* Row 4: Evidence Attachment */}
        <EvidenceAttachmentCard evidence={evidence} />

        {/* Row 5: Consent Checkbox */}
        <div className="flex flex-col gap-xs pt-xs">
          <label className="flex items-start gap-sm cursor-pointer select-none">
            <input
              type="checkbox"
              checked={formData.consentChecked}
              onChange={(e) => handleInputChange('consentChecked', e.target.checked)}
              className="mt-0.5 rounded border-light-outline text-light-primary focus:ring-light-primary"
            />
            <span className="font-body text-body-sm text-light-on-surface-variant leading-relaxed">
              I have reviewed the location, description, and attached media and understand that official submission happens on the Hello Sarkar portal.
            </span>
          </label>
          {errors.consentChecked && (
            <span className="font-label text-label-xs text-alert pl-6">
              {errors.consentChecked}
            </span>
          )}
        </div>

        {/* Row 6: Action Buttons Footer */}
        <GrievanceActionFooter
          onSaveDraft={handleSaveDraftClick}
          onProceed={handleProceedClick}
        />
      </form>
    </section>
  );
};
