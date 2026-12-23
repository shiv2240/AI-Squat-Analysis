# Testing and Validation Plan



### Test video matrix
1. Clear side view, full body and bar visible, multiple repetitions.
2. Common sample from assignment.
3. Partial-depth squat.
4. Barbell occluded or out of frame.
5. Poor lighting / motion blur.
6. Feet or head cropped.
7. Front/oblique view instead of side view.
8. Corrupt or unsupported file.
9. Very long or oversized file.
10. Different squat style (high-bar/front squat) to verify style warning and avoid applying low-bar cues blindly.

### Metrics to record
- Rep detection precision/recall against manually labelled reps.
- Bottom-frame timestamp error against manual review.
- Landmark detection availability and confidence by body part.
- Bar-track continuity and drift rate.
- Criterion-level agreement with manual evidence review.
- Correct `cannot_assess` rate on unsuitable footage.
- End-to-end processing time, peak memory, and AI cost per video.

### Required automated tests
- Geometry angle calculations, zero-length vector handling, cosine clipping.
- Rep state machine transitions and noisy signal handling.
- Skill schema validation and source reference presence.
- Assessment status contract and cannot-assess behavior.
- Upload validation and path safety.
- API response schema and job state transitions.
- Frontend upload errors, polling, video synchronization, and findings rendering.

