import type { Caption } from '@remotion/captions';
import { createTikTokStyleCaptions } from '@remotion/captions';
import React, { useMemo } from 'react';
import {
	Interactive,
	useCurrentFrame,
	useVideoConfig,
	type InteractiveTransformProps,
	type InteractivitySchema,
	type SequenceProps,
} from 'remotion';

type BasicCaptionsProps = InteractiveTransformProps &
	Pick<SequenceProps, 'width'> & {
		readonly captions: Caption[];
		readonly combineTokensWithinMilliseconds?: number;
		readonly safeZonePercent?: number;
		readonly maxFontSize?: number;
		readonly minFontSize?: number;
		readonly collisionPadding?: number;
	};

const defaultCombineTokensWithinMilliseconds = 3000;
const defaultWidth = 900;
const defaultSafeZonePercent = 0.9; // 90% safe zone
const defaultMaxFontSize = 64;
const defaultMinFontSize = 32;
const defaultCollisionPadding = 80;

const basicCaptionsSchema = {
	...Interactive.captionsSchema,
	width: {
		type: 'number',
		min: 1,
		step: 1,
		default: undefined,
		description: 'Caption area width',
		hiddenFromList: false,
	},
	combineTokensWithinMilliseconds: {
		type: 'number',
		min: 0,
		step: 50,
		default: defaultCombineTokensWithinMilliseconds,
		description: 'Time between caption pages',
		hiddenFromList: false,
	},
	safeZonePercent: {
		type: 'number',
		min: 0.5,
		max: 1,
		step: 0.05,
		default: defaultSafeZonePercent,
		description: 'Safe zone percentage (0.5-1.0)',
		hiddenFromList: false,
	},
	maxFontSize: {
		type: 'number',
		min: 20,
		max: 120,
		step: 2,
		default: defaultMaxFontSize,
		description: 'Maximum font size',
		hiddenFromList: false,
	},
	minFontSize: {
		type: 'number',
		min: 16,
		max: 80,
		step: 2,
		default: defaultMinFontSize,
		description: 'Minimum font size',
		hiddenFromList: false,
	},
	collisionPadding: {
		type: 'number',
		min: 0,
		max: 200,
		step: 10,
		default: defaultCollisionPadding,
		description: 'Bottom padding to avoid B-Roll collision',
		hiddenFromList: false,
	},
} as const satisfies InteractivitySchema;

// Calculate optimal font size based on text length and available width
function calculateFontSize(
	text: string,
	availableWidth: number,
	maxFontSize: number,
	minFontSize: number,
	lineHeight: number = 1.2
): number {
	const charsPerLine = Math.max(text.length, 1);
	// Estimate character width as ~0.6 * fontSize
	const estimatedCharWidth = 0.6;
	const maxCharsPerLine = Math.floor(availableWidth / (maxFontSize * estimatedCharWidth));

	if (maxCharsPerLine >= charsPerLine) {
		return maxFontSize;
	}

	// Scale down font size to fit
	const scaleFactor = maxCharsPerLine / charsPerLine;
	const scaledSize = maxFontSize * scaleFactor;
	return Math.max(minFontSize, Math.min(maxFontSize, scaledSize));
}

// Wrap text to fit within width
function wrapText(text: string, maxCharsPerLine: number): string {
	const words = text.split(' ');
	const lines: string[] = [];
	let currentLine = '';

	for (const word of words) {
		const testLine = currentLine ? `${currentLine} ${word}` : word;
		if (testLine.length <= maxCharsPerLine) {
			currentLine = testLine;
		} else {
			if (currentLine) lines.push(currentLine);
			currentLine = word;
		}
	}
	if (currentLine) lines.push(currentLine);

	return lines.join('\n');
}

const BasicCaptionsContent: React.FC<BasicCaptionsProps> = ({
	captions,
	combineTokensWithinMilliseconds = defaultCombineTokensWithinMilliseconds,
	style,
	width = defaultWidth,
	safeZonePercent = defaultSafeZonePercent,
	maxFontSize = defaultMaxFontSize,
	minFontSize = defaultMinFontSize,
	collisionPadding = defaultCollisionPadding,
}) => {
	const frame = useCurrentFrame();
	const { fps, height: videoHeight } = useVideoConfig();
	const pages = useMemo(
		() =>
			createTikTokStyleCaptions({
				captions,
				combineTokensWithinMilliseconds,
			}).pages,
		[captions, combineTokensWithinMilliseconds],
	);
	const currentTimeMs = (frame / fps) * 1000;
	const page = pages.find(
		(candidate) =>
			currentTimeMs >= candidate.startMs &&
			currentTimeMs < candidate.startMs + candidate.durationMs,
	);

	// Calculate safe zone dimensions
	const safeWidth = Math.floor(width * safeZonePercent);
	const safeHeight = Math.floor(videoHeight * safeZonePercent);
	const maxCharsPerLine = Math.floor(safeWidth / (maxFontSize * 0.6));

	// Calculate dynamic font size if page exists
	const dynamicFontSize = page
		? calculateFontSize(page.text.trim(), safeWidth, maxFontSize, minFontSize)
		: maxFontSize;

	// Calculate wrapped text
	const wrappedText = page
		? wrapText(page.text.trim(), maxCharsPerLine)
		: '';

	// Bottom safe zone position with collision padding for B-Roll
	const bottomPosition = Math.floor((videoHeight - safeHeight) / 2) + collisionPadding;

	return (
		<div
			style={{
				alignItems: 'center',
				display: 'flex',
				justifyContent: 'center',
				width: safeWidth,
				maxWidth: safeWidth,
				...style,
			}}
		>
			{page ? (
				<div
					style={{
						backgroundColor: 'rgba(15, 23, 42, 0.85)',
						border: '1px solid rgba(56, 189, 248, 0.3)',
						borderRadius: '16px',
						color: '#f8fafc',
						fontFamily: '"Inter", "Segoe UI", Roboto, sans-serif',
						fontSize: dynamicFontSize,
						fontWeight: 600,
						lineHeight: 1.3,
						padding: '16px 24px',
						textAlign: 'center',
						textWrap: 'balance',
						whiteSpace: 'pre-wrap',
						boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.1)',
						backdropFilter: 'blur(8px)',
						maxWidth: safeWidth,
						wordBreak: 'break-word',
						overflowWrap: 'anywhere',
					}}
				>
					{wrappedText}
				</div>
			) : null}
		</div>
	);
};

export const BasicCaptions = Interactive.create({
	Component: BasicCaptionsContent,
	componentName: '<BasicCaptions>',
	schema: basicCaptionsSchema,
});