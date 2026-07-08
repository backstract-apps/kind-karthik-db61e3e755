from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Exercises(BaseModel):
    session_id: int
    name: str
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None


class ReadExercises(BaseModel):
    session_id: int
    name: str
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None
    class Config:
        from_attributes = True


class FitnessGoals(BaseModel):
    user_id: int
    goal_type: str
    target_value: int
    start_date_dt: Any
    end_date_dt: Any
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadFitnessGoals(BaseModel):
    user_id: int
    goal_type: str
    target_value: int
    start_date_dt: Any
    end_date_dt: Any
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: int
    height_cm: Optional[float]=None
    fitness_goal: Optional[str]=None
    birth_date_dt: Optional[Any]=None
    current_weight_kg: Optional[float]=None
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: int
    height_cm: Optional[float]=None
    fitness_goal: Optional[str]=None
    birth_date_dt: Optional[Any]=None
    current_weight_kg: Optional[float]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class TemplateExercises(BaseModel):
    template_id: int
    exercise_name: str
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    duration_minutes: Optional[Union[int, float]]=None


class ReadTemplateExercises(BaseModel):
    template_id: int
    exercise_name: str
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    duration_minutes: Optional[Union[int, float]]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WeightLogs(BaseModel):
    user_id: int
    weight_kg: float
    recorded_at_dt: Any
    notes: Optional[str]=None


class ReadWeightLogs(BaseModel):
    user_id: int
    weight_kg: float
    recorded_at_dt: Any
    notes: Optional[str]=None
    class Config:
        from_attributes = True


class WorkoutSessions(BaseModel):
    user_id: int
    name: str
    date_dt: Any
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadWorkoutSessions(BaseModel):
    user_id: int
    name: str
    date_dt: Any
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WorkoutTemplates(BaseModel):
    user_id: int
    template_name: str
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadWorkoutTemplates(BaseModel):
    user_id: int
    template_name: str
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTemplateExercises(BaseModel):
    template_id: Union[int, float] = Field(...)
    exercise_name: str = Field(..., max_length=255)
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    duration_minutes: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PutTemplateExercisesId(BaseModel):
    id: str = Field(..., max_length=100)
    template_id: Union[int, float] = Field(...)
    exercise_name: str = Field(..., max_length=255)
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    duration_minutes: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    height_cm: Optional[Any]=None
    fitness_goal: Optional[str]=None
    birth_date_dt: Optional[str]=None
    current_weight_kg: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    height_cm: Optional[Any]=None
    fitness_goal: Optional[str]=None
    birth_date_dt: Optional[str]=None
    current_weight_kg: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostExercises(BaseModel):
    session_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=255)
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PutExercisesId(BaseModel):
    id: str = Field(..., max_length=100)
    session_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=255)
    category: Optional[str]=None
    sets: Optional[Union[int, float]]=None
    reps: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None

    class Config:
        from_attributes = True



class PostWeightLogs(BaseModel):
    user_id: Union[int, float] = Field(...)
    weight_kg: Any = Field(...)
    recorded_at_dt: str = Field(..., max_length=100)
    notes: Optional[str]=None

    class Config:
        from_attributes = True



class PutWeightLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    weight_kg: Any = Field(...)
    recorded_at_dt: str = Field(..., max_length=100)
    notes: Optional[str]=None

    class Config:
        from_attributes = True



class PostFitnessGoals(BaseModel):
    user_id: Union[int, float] = Field(...)
    goal_type: str = Field(..., max_length=50)
    target_value: Union[int, float] = Field(...)
    start_date_dt: str = Field(..., max_length=100)
    end_date_dt: str = Field(..., max_length=100)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFitnessGoalsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    goal_type: str = Field(..., max_length=50)
    target_value: Union[int, float] = Field(...)
    start_date_dt: str = Field(..., max_length=100)
    end_date_dt: str = Field(..., max_length=100)
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWorkoutSessions(BaseModel):
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=255)
    date_dt: str = Field(..., max_length=100)
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWorkoutSessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=255)
    date_dt: str = Field(..., max_length=100)
    duration_minutes: Optional[Union[int, float]]=None
    calories_burned: Optional[Union[int, float]]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWorkoutTemplates(BaseModel):
    user_id: Union[int, float] = Field(...)
    template_name: str = Field(..., max_length=255)
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWorkoutTemplatesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    template_name: str = Field(..., max_length=255)
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTemplateExercisesIdQueryParams(BaseModel):
    """Query parameter validation for get_template_exercises_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetExercisesIdQueryParams(BaseModel):
    """Query parameter validation for get_exercises_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteExercisesIdQueryParams(BaseModel):
    """Query parameter validation for delete_exercises_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWeightLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_weight_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFitnessGoalsIdQueryParams(BaseModel):
    """Query parameter validation for get_fitness_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFitnessGoalsIdQueryParams(BaseModel):
    """Query parameter validation for delete_fitness_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTemplateExercisesIdQueryParams(BaseModel):
    """Query parameter validation for delete_template_exercises_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWorkoutSessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_workout_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWeightLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_weight_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWorkoutSessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_workout_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWorkoutTemplatesIdQueryParams(BaseModel):
    """Query parameter validation for get_workout_templates_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWorkoutTemplatesIdQueryParams(BaseModel):
    """Query parameter validation for delete_workout_templates_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
