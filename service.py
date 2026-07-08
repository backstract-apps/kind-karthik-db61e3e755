from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_template_exercises(
    request: Request,
    db: Session,
):

    query = db.query(models.TemplateExercises)

    template_exercises_all = query.all()
    template_exercises_all = (
        [new_data.to_dict() for new_data in template_exercises_all]
        if template_exercises_all
        else template_exercises_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"template_exercises_all": template_exercises_all},
    }
    return res


async def get_template_exercises_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TemplateExercises)
    query = query.filter(and_(models.TemplateExercises.id == id))

    template_exercises_one = query.first()

    template_exercises_one = (
        (
            template_exercises_one.to_dict()
            if hasattr(template_exercises_one, "to_dict")
            else vars(template_exercises_one)
        )
        if template_exercises_one
        else template_exercises_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"template_exercises_one": template_exercises_one},
    }
    return res


async def post_template_exercises(
    request: Request,
    db: Session,
    raw_data: schemas.PostTemplateExercises,
):
    template_id: Union[int, float] = raw_data.template_id
    exercise_name: str = raw_data.exercise_name
    category: str = raw_data.category
    sets: Union[int, float] = raw_data.sets
    reps: Union[int, float] = raw_data.reps
    weight_kg: float = raw_data.weight_kg
    duration_minutes: Union[int, float] = raw_data.duration_minutes

    record_to_be_added = {
        "reps": reps,
        "sets": sets,
        "category": category,
        "weight_kg": weight_kg,
        "template_id": template_id,
        "exercise_name": exercise_name,
        "duration_minutes": duration_minutes,
    }
    new_template_exercises = models.TemplateExercises(**record_to_be_added)
    db.add(new_template_exercises)
    db.commit()
    db.refresh(new_template_exercises)
    template_exercises_inserted_record = new_template_exercises.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "template_exercises_inserted_record": template_exercises_inserted_record
        },
    }
    return res


async def put_template_exercises_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTemplateExercisesId,
):
    id: str = raw_data.id
    template_id: Union[int, float] = raw_data.template_id
    exercise_name: str = raw_data.exercise_name
    category: str = raw_data.category
    sets: Union[int, float] = raw_data.sets
    reps: Union[int, float] = raw_data.reps
    weight_kg: float = raw_data.weight_kg
    duration_minutes: Union[int, float] = raw_data.duration_minutes

    query = db.query(models.TemplateExercises)
    query = query.filter(and_(models.TemplateExercises.id == id))
    template_exercises_edited_record = query.first()

    if template_exercises_edited_record:
        for key, value in {
            "id": id,
            "reps": reps,
            "sets": sets,
            "category": category,
            "weight_kg": weight_kg,
            "template_id": template_id,
            "exercise_name": exercise_name,
            "duration_minutes": duration_minutes,
        }.items():
            setattr(template_exercises_edited_record, key, value)

        db.commit()

        db.refresh(template_exercises_edited_record)

        template_exercises_edited_record = (
            template_exercises_edited_record.to_dict()
            if hasattr(template_exercises_edited_record, "to_dict")
            else vars(template_exercises_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"template_exercises_edited_record": template_exercises_edited_record},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    height_cm: float = raw_data.height_cm
    fitness_goal: str = raw_data.fitness_goal
    birth_date_dt: str = convert_to_datetime(raw_data.birth_date_dt)
    current_weight_kg: float = raw_data.current_weight_kg
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "height_cm": height_cm,
        "fitness_goal": fitness_goal,
        "birth_date_dt": birth_date_dt,
        "created_at_dt": created_at_dt,
        "current_weight_kg": current_weight_kg,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    height_cm: float = raw_data.height_cm
    fitness_goal: str = raw_data.fitness_goal
    birth_date_dt: str = convert_to_datetime(raw_data.birth_date_dt)
    current_weight_kg: float = raw_data.current_weight_kg
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "height_cm": height_cm,
            "fitness_goal": fitness_goal,
            "birth_date_dt": birth_date_dt,
            "created_at_dt": created_at_dt,
            "current_weight_kg": current_weight_kg,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def get_exercises(
    request: Request,
    db: Session,
):

    query = db.query(models.Exercises)

    exercises_all = query.all()
    exercises_all = (
        [new_data.to_dict() for new_data in exercises_all]
        if exercises_all
        else exercises_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"exercises_all": exercises_all},
    }
    return res


async def get_exercises_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Exercises)
    query = query.filter(and_(models.Exercises.id == id))

    exercises_one = query.first()

    exercises_one = (
        (
            exercises_one.to_dict()
            if hasattr(exercises_one, "to_dict")
            else vars(exercises_one)
        )
        if exercises_one
        else exercises_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"exercises_one": exercises_one},
    }
    return res


async def post_exercises(
    request: Request,
    db: Session,
    raw_data: schemas.PostExercises,
):
    session_id: Union[int, float] = raw_data.session_id
    name: str = raw_data.name
    category: str = raw_data.category
    sets: Union[int, float] = raw_data.sets
    reps: Union[int, float] = raw_data.reps
    weight_kg: float = raw_data.weight_kg
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned

    record_to_be_added = {
        "name": name,
        "reps": reps,
        "sets": sets,
        "category": category,
        "weight_kg": weight_kg,
        "session_id": session_id,
        "calories_burned": calories_burned,
        "duration_minutes": duration_minutes,
    }
    new_exercises = models.Exercises(**record_to_be_added)
    db.add(new_exercises)
    db.commit()
    db.refresh(new_exercises)
    exercises_inserted_record = new_exercises.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"exercises_inserted_record": exercises_inserted_record},
    }
    return res


async def put_exercises_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutExercisesId,
):
    id: str = raw_data.id
    session_id: Union[int, float] = raw_data.session_id
    name: str = raw_data.name
    category: str = raw_data.category
    sets: Union[int, float] = raw_data.sets
    reps: Union[int, float] = raw_data.reps
    weight_kg: float = raw_data.weight_kg
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned

    query = db.query(models.Exercises)
    query = query.filter(and_(models.Exercises.id == id))
    exercises_edited_record = query.first()

    if exercises_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "reps": reps,
            "sets": sets,
            "category": category,
            "weight_kg": weight_kg,
            "session_id": session_id,
            "calories_burned": calories_burned,
            "duration_minutes": duration_minutes,
        }.items():
            setattr(exercises_edited_record, key, value)

        db.commit()

        db.refresh(exercises_edited_record)

        exercises_edited_record = (
            exercises_edited_record.to_dict()
            if hasattr(exercises_edited_record, "to_dict")
            else vars(exercises_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"exercises_edited_record": exercises_edited_record},
    }
    return res


async def delete_exercises_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Exercises)
    query = query.filter(and_(models.Exercises.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        exercises_deleted = record_to_delete.to_dict()
    else:
        exercises_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"exercises_deleted": exercises_deleted},
    }
    return res


async def get_weight_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.WeightLogs)

    weight_logs_all = query.all()
    weight_logs_all = (
        [new_data.to_dict() for new_data in weight_logs_all]
        if weight_logs_all
        else weight_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"weight_logs_all": weight_logs_all},
    }
    return res


async def get_weight_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WeightLogs)
    query = query.filter(and_(models.WeightLogs.id == id))

    weight_logs_one = query.first()

    weight_logs_one = (
        (
            weight_logs_one.to_dict()
            if hasattr(weight_logs_one, "to_dict")
            else vars(weight_logs_one)
        )
        if weight_logs_one
        else weight_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"weight_logs_one": weight_logs_one},
    }
    return res


async def post_weight_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostWeightLogs,
):
    user_id: Union[int, float] = raw_data.user_id
    weight_kg: float = raw_data.weight_kg
    recorded_at_dt: str = convert_to_datetime(raw_data.recorded_at_dt)
    notes: str = raw_data.notes

    record_to_be_added = {
        "notes": notes,
        "user_id": user_id,
        "weight_kg": weight_kg,
        "recorded_at_dt": recorded_at_dt,
    }
    new_weight_logs = models.WeightLogs(**record_to_be_added)
    db.add(new_weight_logs)
    db.commit()
    db.refresh(new_weight_logs)
    weight_logs_inserted_record = new_weight_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"weight_logs_inserted_record": weight_logs_inserted_record},
    }
    return res


async def put_weight_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWeightLogsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    weight_kg: float = raw_data.weight_kg
    recorded_at_dt: str = convert_to_datetime(raw_data.recorded_at_dt)
    notes: str = raw_data.notes

    query = db.query(models.WeightLogs)
    query = query.filter(and_(models.WeightLogs.id == id))
    weight_logs_edited_record = query.first()

    if weight_logs_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "user_id": user_id,
            "weight_kg": weight_kg,
            "recorded_at_dt": recorded_at_dt,
        }.items():
            setattr(weight_logs_edited_record, key, value)

        db.commit()

        db.refresh(weight_logs_edited_record)

        weight_logs_edited_record = (
            weight_logs_edited_record.to_dict()
            if hasattr(weight_logs_edited_record, "to_dict")
            else vars(weight_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"weight_logs_edited_record": weight_logs_edited_record},
    }
    return res


async def get_fitness_goals(
    request: Request,
    db: Session,
):

    query = db.query(models.FitnessGoals)

    fitness_goals_all = query.all()
    fitness_goals_all = (
        [new_data.to_dict() for new_data in fitness_goals_all]
        if fitness_goals_all
        else fitness_goals_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fitness_goals_all": fitness_goals_all},
    }
    return res


async def get_fitness_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FitnessGoals)
    query = query.filter(and_(models.FitnessGoals.id == id))

    fitness_goals_one = query.first()

    fitness_goals_one = (
        (
            fitness_goals_one.to_dict()
            if hasattr(fitness_goals_one, "to_dict")
            else vars(fitness_goals_one)
        )
        if fitness_goals_one
        else fitness_goals_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fitness_goals_one": fitness_goals_one},
    }
    return res


async def post_fitness_goals(
    request: Request,
    db: Session,
    raw_data: schemas.PostFitnessGoals,
):
    user_id: Union[int, float] = raw_data.user_id
    goal_type: str = raw_data.goal_type
    target_value: Union[int, float] = raw_data.target_value
    start_date_dt: str = convert_to_datetime(raw_data.start_date_dt)
    end_date_dt: str = convert_to_datetime(raw_data.end_date_dt)
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "goal_type": goal_type,
        "is_active": is_active,
        "end_date_dt": end_date_dt,
        "target_value": target_value,
        "created_at_dt": created_at_dt,
        "start_date_dt": start_date_dt,
    }
    new_fitness_goals = models.FitnessGoals(**record_to_be_added)
    db.add(new_fitness_goals)
    db.commit()
    db.refresh(new_fitness_goals)
    fitness_goals_inserted_record = new_fitness_goals.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fitness_goals_inserted_record": fitness_goals_inserted_record},
    }
    return res


async def put_fitness_goals_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFitnessGoalsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    goal_type: str = raw_data.goal_type
    target_value: Union[int, float] = raw_data.target_value
    start_date_dt: str = convert_to_datetime(raw_data.start_date_dt)
    end_date_dt: str = convert_to_datetime(raw_data.end_date_dt)
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.FitnessGoals)
    query = query.filter(and_(models.FitnessGoals.id == id))
    fitness_goals_edited_record = query.first()

    if fitness_goals_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "goal_type": goal_type,
            "is_active": is_active,
            "end_date_dt": end_date_dt,
            "target_value": target_value,
            "created_at_dt": created_at_dt,
            "start_date_dt": start_date_dt,
        }.items():
            setattr(fitness_goals_edited_record, key, value)

        db.commit()

        db.refresh(fitness_goals_edited_record)

        fitness_goals_edited_record = (
            fitness_goals_edited_record.to_dict()
            if hasattr(fitness_goals_edited_record, "to_dict")
            else vars(fitness_goals_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fitness_goals_edited_record": fitness_goals_edited_record},
    }
    return res


async def delete_fitness_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FitnessGoals)
    query = query.filter(and_(models.FitnessGoals.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        fitness_goals_deleted = record_to_delete.to_dict()
    else:
        fitness_goals_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fitness_goals_deleted": fitness_goals_deleted},
    }
    return res


async def delete_template_exercises_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TemplateExercises)
    query = query.filter(and_(models.TemplateExercises.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        template_exercises_deleted = record_to_delete.to_dict()
    else:
        template_exercises_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"template_exercises_deleted": template_exercises_deleted},
    }
    return res


async def get_workout_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.WorkoutSessions)

    workout_sessions_all = query.all()
    workout_sessions_all = (
        [new_data.to_dict() for new_data in workout_sessions_all]
        if workout_sessions_all
        else workout_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_sessions_all": workout_sessions_all},
    }
    return res


async def get_workout_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WorkoutSessions)
    query = query.filter(and_(models.WorkoutSessions.id == id))

    workout_sessions_one = query.first()

    workout_sessions_one = (
        (
            workout_sessions_one.to_dict()
            if hasattr(workout_sessions_one, "to_dict")
            else vars(workout_sessions_one)
        )
        if workout_sessions_one
        else workout_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_sessions_one": workout_sessions_one},
    }
    return res


async def post_workout_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostWorkoutSessions,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    date_dt: str = convert_to_datetime(raw_data.date_dt)
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "notes": notes,
        "date_dt": date_dt,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "calories_burned": calories_burned,
        "duration_minutes": duration_minutes,
    }
    new_workout_sessions = models.WorkoutSessions(**record_to_be_added)
    db.add(new_workout_sessions)
    db.commit()
    db.refresh(new_workout_sessions)
    workout_sessions_inserted_record = new_workout_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_sessions_inserted_record": workout_sessions_inserted_record},
    }
    return res


async def put_workout_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWorkoutSessionsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    date_dt: str = convert_to_datetime(raw_data.date_dt)
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WorkoutSessions)
    query = query.filter(and_(models.WorkoutSessions.id == id))
    workout_sessions_edited_record = query.first()

    if workout_sessions_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "notes": notes,
            "date_dt": date_dt,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "calories_burned": calories_burned,
            "duration_minutes": duration_minutes,
        }.items():
            setattr(workout_sessions_edited_record, key, value)

        db.commit()

        db.refresh(workout_sessions_edited_record)

        workout_sessions_edited_record = (
            workout_sessions_edited_record.to_dict()
            if hasattr(workout_sessions_edited_record, "to_dict")
            else vars(workout_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_sessions_edited_record": workout_sessions_edited_record},
    }
    return res


async def delete_weight_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WeightLogs)
    query = query.filter(and_(models.WeightLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        weight_logs_deleted = record_to_delete.to_dict()
    else:
        weight_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"weight_logs_deleted": weight_logs_deleted},
    }
    return res


async def delete_workout_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WorkoutSessions)
    query = query.filter(and_(models.WorkoutSessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        workout_sessions_deleted = record_to_delete.to_dict()
    else:
        workout_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_sessions_deleted": workout_sessions_deleted},
    }
    return res


async def get_workout_templates(
    request: Request,
    db: Session,
):

    query = db.query(models.WorkoutTemplates)

    workout_templates_all = query.all()
    workout_templates_all = (
        [new_data.to_dict() for new_data in workout_templates_all]
        if workout_templates_all
        else workout_templates_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_templates_all": workout_templates_all},
    }
    return res


async def get_workout_templates_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WorkoutTemplates)
    query = query.filter(and_(models.WorkoutTemplates.id == id))

    workout_templates_one = query.first()

    workout_templates_one = (
        (
            workout_templates_one.to_dict()
            if hasattr(workout_templates_one, "to_dict")
            else vars(workout_templates_one)
        )
        if workout_templates_one
        else workout_templates_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_templates_one": workout_templates_one},
    }
    return res


async def post_workout_templates(
    request: Request,
    db: Session,
    raw_data: schemas.PostWorkoutTemplates,
):
    user_id: Union[int, float] = raw_data.user_id
    template_name: str = raw_data.template_name
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "notes": notes,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "template_name": template_name,
    }
    new_workout_templates = models.WorkoutTemplates(**record_to_be_added)
    db.add(new_workout_templates)
    db.commit()
    db.refresh(new_workout_templates)
    workout_templates_inserted_record = new_workout_templates.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "workout_templates_inserted_record": workout_templates_inserted_record
        },
    }
    return res


async def put_workout_templates_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWorkoutTemplatesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    template_name: str = raw_data.template_name
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WorkoutTemplates)
    query = query.filter(and_(models.WorkoutTemplates.id == id))
    workout_templates_edited_record = query.first()

    if workout_templates_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "template_name": template_name,
        }.items():
            setattr(workout_templates_edited_record, key, value)

        db.commit()

        db.refresh(workout_templates_edited_record)

        workout_templates_edited_record = (
            workout_templates_edited_record.to_dict()
            if hasattr(workout_templates_edited_record, "to_dict")
            else vars(workout_templates_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_templates_edited_record": workout_templates_edited_record},
    }
    return res


async def delete_workout_templates_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WorkoutTemplates)
    query = query.filter(and_(models.WorkoutTemplates.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        workout_templates_deleted = record_to_delete.to_dict()
    else:
        workout_templates_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workout_templates_deleted": workout_templates_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaGl2YW0wOTM2OEBtYXlzb24uZGV2IiwgInVzZXJfaWQiOiAiMDA0NThkOWYxNDhmNDM3NGExYWI0YTg3MDBmMzVjNGIiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiMDA0NThkOWYxNDhmNDM3NGExYWI0YTg3MDBmMzVjNGIiLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODQwOTIzOTksICJleHBpcnlfdGltZSI6IDE3ODQwOTIzOTl9XAKaaFr4ltKwg-CadJKK0BE9jqNLT4RxICbDiyD2_2JM19ke3QZy0zNOQoZGV14DQp9LHVfBUHpKpBFQxIpdDw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_c325d603be2449ac864ab590ebe662f9",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """KS8lNkPgQpLcJemBHWDUrIvL1xNwKCdb-4q0Ro6FmhA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """KS8lNkPgQpLcJemBHWDUrIvL1xNwKCdb-4q0Ro6FmhA=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """KS8lNkPgQpLcJemBHWDUrIvL1xNwKCdb-4q0Ro6FmhA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res
