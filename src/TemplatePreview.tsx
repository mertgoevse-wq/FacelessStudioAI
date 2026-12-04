import React from 'react';

interface TemplatePreviewProps {
  templateName: string;
  typography: string;
  motionSignature: string;
  primaryColor: string;
  secondaryColor: string;
  onSelect?: () => void;
}

export const TemplatePreview: React.FC<TemplatePreviewProps> = ({
  templateName,
  typography,
  motionSignature,
  primaryColor,
  secondaryColor,
  onSelect,
}) => {
  return (
    <div
      className="p-5 rounded-xl border border-gray-700 bg-gray-900 text-white shadow-xl hover:border-emerald-500 transition-all cursor-pointer flex flex-col justify-between"
      style={{ backgroundColor: primaryColor }}
      onClick={onSelect}
    >
      <div>
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-lg font-bold tracking-wide" style={{ fontFamily: typography }}>
            {templateName}
          </h3>
          <span
            className="w-4 h-4 rounded-full border border-white/20 shadow-inner"
            style={{ backgroundColor: secondaryColor }}
          />
        </div>
        <p className="text-xs text-gray-400 mb-4">
          Typography: <span className="text-gray-200">{typography}</span> | Motion: <span className="text-gray-200">{motionSignature}</span>
        </p>
      </div>

      <div className="bg-black/40 p-3 rounded-lg border border-white/10 flex items-center justify-center">
        <div className="text-xs text-emerald-400 font-mono animate-pulse">
          ▶ Preview Active ({motionSignature})
        </div>
      </div>
    </div>
  );
};

export default TemplatePreview;
