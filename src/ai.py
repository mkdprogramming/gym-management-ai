"""Local rule-based workout heuristic — no external AI service or key.

``recommend_workout`` applies transparent rules over a small exercise
catalogue: goal selects the pool, level scales sets/reps/rest, and
days-per-week selects the weekly split. An optional ``OPENAI_API_KEY``
hook is mentioned only in ``.env.example`` / ``README.md`` for a future
enhancement; it is never required.
"""

# (name, muscle group, calories per set)
_EXERCISES = {
    "weight_loss": [("Brisk Treadmill Walk", "cardio", 45), ("Jump Rope", "cardio", 60),
        ("Kettlebell Swing", "full body", 55), ("Burpees", "full body", 50),
        ("Cycling (Stationary)", "cardio", 48), ("Battle Ropes", "upper body", 52),
        ("Bodyweight Squats", "legs", 35), ("Mountain Climbers", "core", 40)],
    "muscle_gain": [("Barbell Squat", "legs", 40), ("Bench Press", "chest", 38),
        ("Deadlift", "back", 45), ("Overhead Press", "shoulders", 32),
        ("Barbell Row", "back", 36), ("Pull-Up", "back", 30),
        ("Dumbbell Lunges", "legs", 34), ("Bicep Curl", "arms", 22)],
    "fitness": [("Push-Up", "chest", 28), ("Goblet Squat", "legs", 32),
        ("Plank", "core", 18), ("Dumbbell Row", "back", 30),
        ("Jumping Jacks", "cardio", 35), ("Glute Bridge", "legs", 25),
        ("Shoulder Press", "shoulders", 28), ("Russian Twist", "core", 22)],
}
# level -> (sets, reps, rest_seconds, intensity)
_LEVELS = {"beginner": (3, 10, 90, "light"), "intermediate": (4, 10, 75, "moderate"),
           "advanced": (5, 8, 60, "high")}
_SPLITS = {1: ["Full Body"], 2: ["Upper Body", "Lower Body"],
    3: ["Push", "Pull", "Legs"], 4: ["Push", "Pull", "Legs", "Full Body"],
    5: ["Push", "Pull", "Legs", "Upper Body", "Lower Body"],
    6: ["Push", "Pull", "Legs", "Push", "Pull", "Legs"],
    7: ["Push", "Pull", "Legs", "Push", "Pull", "Legs", "Active Recovery"]}


def recommend_workout(goal, level, days_per_week=3):
    """Return a plan: exercises with sets/reps/rest, split, calories.

    Estimated calories are a rough per-session figure (sets x
    calories-per-set summed over the day's exercises), not medical data.
    """
    goal, level = goal.lower(), level.lower()
    if goal not in _EXERCISES:
        raise ValueError(f"Unknown goal: {goal!r}")
    if level not in _LEVELS:
        raise ValueError(f"Unknown level: {level!r}")
    days = max(1, min(7, int(days_per_week)))
    sets, reps, rest, intensity = _LEVELS[level]
    pool, split = _EXERCISES[goal], _SPLITS[days]
    per_day = max(4, min(6, len(pool) // 2))
    plan, total = [], 0
    for i, focus in enumerate(split):
        start = (i * 2) % len(pool)
        chosen = [pool[(start + j) % len(pool)] for j in range(per_day)]
        exercises = [{"name": n, "muscle_group": m, "sets": sets,
                      "reps": reps, "rest_seconds": rest} for n, m, _ in chosen]
        calories = sum(sets * k for _, _, k in chosen)
        total += calories
        plan.append({"day": i + 1, "focus": focus, "exercises": exercises,
                     "estimated_calories": calories})
    return {"goal": goal, "level": level, "intensity": intensity,
            "days_per_week": days, "weekly_split": split, "plan": plan,
            "estimated_calories_per_session": round(total / days),
            "note": "Local rule-based heuristic — no external AI service used. "
                    "Warm up 5-10 minutes and stop if you feel pain."}
