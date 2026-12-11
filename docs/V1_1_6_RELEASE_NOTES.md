# Northbound v1.1.6

Released: December 11, 2026

This update improves Game reward eligibility, Scavenger Hunt photo submissions, and Bingo and Scavenger Hunt progress tracking.

## Game Reward Eligibility

- Fixed an issue where previous Floater assignments could prevent eligible Readers from receiving Game rewards in their current Challenge.
- Participating Readers who also serve as Team Leaders or Hosts can now be correctly selected when otherwise eligible.
- Existing reward permissions and current-Challenge Floater restrictions remain unchanged.

## Bingo and Scavenger Hunt Progress

- Associated book titles are now displayed directly alongside pending and completed book prompts.
- Readers can easily identify which books they have submitted for each prompt through My Prompt Progress.
- Authorized staff can view the same information through Prompt Progress Reports.
- Book titles link directly to the associated submission when the viewing account has appropriate access.
- Removed redundant zero-point information to make prompt listings easier to read, particularly on mobile devices.

## Scavenger Hunt Photo Submissions

- Improved instructions for obtaining and submitting Discord message links.
- Photo submission forms now clearly indicate whether a Discord message link is required or optional.
- Added clearer validation messages when an image attachment link is submitted instead of a Discord message link.

## Upgrade Notes

- No database migrations are required.
- Existing Challenge settings, submissions, rewards, and earned points remain unchanged.
