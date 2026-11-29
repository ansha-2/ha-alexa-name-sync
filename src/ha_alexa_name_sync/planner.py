"""Deterministic, offline plans; all actual reads and writes are external."""
from dataclasses import dataclass
from enum import Enum
import unicodedata


class Action(str, Enum):
    BLOCKED = "blocked"
    NO_ALIAS = "no_alias"
    UNCHANGED = "unchanged"
    RENAME = "rename"


@dataclass(frozen=True)
class Entity:
    registry_id: str
    entity_id: str
    aliases: tuple[str | None, ...]
    enabled: bool = True
    labels: tuple[str, ...] = ()
    in_scope: bool = True
    device_class: str | None = None
    default_name: str | None = None


@dataclass(frozen=True)
class Endpoint:
    endpoint_id: str
    appliance_id: str
    name: str
    types: tuple[str, ...] = ("LIGHT",)
    name_source: str = "legacy"
    legacy_name: str | None = None


@dataclass(frozen=True)
class Binding:
    registry_id: str
    endpoint_id: str
    appliance_id: str


@dataclass(frozen=True)
class Plan:
    registry_id: str
    action: Action
    reason: str
    endpoint_id: str | None = None
    expected_name: str | None = None
    desired_name: str | None = None


def normalized(value: str) -> str:
    return unicodedata.normalize("NFC", " ".join(value.split())).casefold()


def primary_alias(aliases: tuple[str | None, ...]) -> str | None:
    """Only the first entry counts; None is HA's computed default name."""
    if not isinstance(aliases, tuple):
        raise ValueError("ordered_alias_tuple_required")
    if not aliases or aliases[0] is None:
        return None
    raw = aliases[0]
    if not isinstance(raw, str):
        raise ValueError("invalid_alias_type")
    # Test controls before whitespace normalization so they cannot disappear.
    if any(unicodedata.category(c).startswith("C") for c in raw):
        raise ValueError("control_character_in_alias")
    value = unicodedata.normalize("NFC", " ".join(raw.split()))
    if not value:
        return None
    if len(value) > 128 or any(c in value for c in "#_"):
        raise ValueError("unsupported_pilot_alias")
    return value


# Explicit type families. Unknown sensor classes fail closed.
DOMAIN_TYPES = {
    'light': ('LIGHT',),
    'switch': ('SMARTPLUG', 'SWITCH'),
    'automation': ('SMARTPLUG', 'SWITCH'),
    'cover': ('INTERIOR_BLIND', 'EXTERIOR_BLIND', 'BLIND', 'WINDOW_COVERING'),
}
SENSOR_TYPES = {'temperature': ('TEMPERATURE_SENSOR',), 'humidity': ('HUMIDITY_SENSOR',)}
BINARY_TYPES = {c: ('CONTACT_SENSOR',) for c in ('door', 'window', 'opening', 'garage_door')}
BINARY_TYPES.update({'motion': ('MOTION_SENSOR',)})
SUPPORTED_DOMAINS = frozenset((*DOMAIN_TYPES, 'sensor', 'binary_sensor'))


def compatible_types(entity: Entity) -> tuple[str, ...]:
    domain = entity.entity_id.split('.')[0]
    if domain == 'sensor':
        return SENSOR_TYPES.get(entity.device_class, ())
    if domain == 'binary_sensor':
        return BINARY_TYPES.get(entity.device_class, ())
    return DOMAIN_TYPES.get(domain, ())


def compatible(entity: Entity, endpoint: Endpoint) -> bool:
    return bool(set(compatible_types(entity)).intersection(endpoint.types))


def plan_all(entities: list[Entity], endpoints: list[Endpoint],
             bindings: list[Binding]) -> list[Plan]:
    """Plan against one complete snapshot; never match by a friendly name."""
    candidates: dict[str, str | None] = {}
    errors: dict[str, str] = {}
    for entity in entities:
        try:
            candidates[entity.registry_id] = primary_alias(entity.aliases) if entity.in_scope else None
        except ValueError as exc:
            errors[entity.registry_id] = str(exc)
    result = []
    for entity in entities:
        rid = entity.registry_id
        target = candidates.get(rid)

        def blocked(reason):
            return Plan(rid, Action.BLOCKED, reason)

        if not rid or sum(e.registry_id == rid for e in entities) != 1:
            result.append(blocked("duplicate_or_empty_registry_id"))
            continue
        if not entity.in_scope:
            result.append(blocked('outside_label_scope'))
            continue
        if not entity.enabled:
            result.append(blocked("entity_disabled"))
            continue
        if not compatible_types(entity):
            result.append(blocked("unsupported_entity_type"))
            continue
        if rid in errors:
            result.append(blocked(errors[rid]))
            continue
        if target is None:
            result.append(Plan(rid, Action.NO_ALIAS, "no_explicit_primary_alias"))
            continue
        links = [b for b in bindings if b.registry_id == rid]
        if len(links) != 1:
            result.append(blocked("missing_or_ambiguous_binding"))
            continue
        binding = links[0]
        if sum(b.endpoint_id == binding.endpoint_id for b in bindings) != 1:
            result.append(blocked("endpoint_bound_more_than_once"))
            continue
        if not binding.endpoint_id.startswith("amzn1.alexa.endpoint") or not binding.appliance_id:
            result.append(blocked("invalid_endpoint_identity"))
            continue
        matches = [e for e in endpoints if e.endpoint_id == binding.endpoint_id]
        if len(matches) != 1:
            result.append(blocked("missing_or_ambiguous_endpoint"))
            continue
        endpoint = matches[0]
        if endpoint.appliance_id != binding.appliance_id or not compatible(entity, endpoint):
            result.append(blocked("endpoint_identity_or_type_mismatch"))
            continue
        if any(e.endpoint_id != endpoint.endpoint_id and
               e.appliance_id == endpoint.appliance_id for e in endpoints):
            result.append(blocked("appliance_identity_ambiguous"))
            continue
        if sum(t is not None and normalized(t) == normalized(target)
               for t in candidates.values()) != 1:
            result.append(blocked("duplicate_requested_name"))
            continue
        if any(e.endpoint_id != endpoint.endpoint_id and
               normalized(e.name) == normalized(target) for e in endpoints):
            result.append(blocked("existing_name_collision"))
            continue
        action = Action.UNCHANGED if endpoint.name == target else Action.RENAME
        result.append(Plan(rid, action, "same_name" if action == Action.UNCHANGED
                           else "verified_binding", endpoint.endpoint_id,
                           endpoint.name, target))
    return result


def suggest_bindings(entities: list[Entity], endpoints: list[Endpoint],
                     bindings: list[Binding]) -> dict[str, dict]:
    """Read-only name candidates. A suggestion is never a binding or write plan."""
    bound_entities = {b.registry_id for b in bindings}
    bound_endpoints = {b.endpoint_id for b in bindings}
    choices = {}
    for entity in entities:
        if not entity.registry_id or sum(e.registry_id == entity.registry_id for e in entities) != 1 or not entity.in_scope or not entity.enabled or not compatible_types(entity) or entity.registry_id in bound_entities:
            continue
        names = []
        if isinstance(entity.default_name, str) and entity.default_name.strip():
            names.append(('ha_default', normalized(entity.default_name)))
        try:
            alias = primary_alias(entity.aliases)
        except ValueError:
            alias = None
        if alias:
            names.append(('ha_alias', normalized(alias)))
        candidates = []
        # Prefer current Alexa names; legacy names are explicitly identified.
        for legacy in (False, True):
            for basis, name in names:
                found = [ep for ep in endpoints if ep.endpoint_id not in bound_endpoints
                         and compatible(entity, ep)
                         and isinstance(ep.legacy_name if legacy else ep.name, str)
                         and normalized(ep.legacy_name if legacy else ep.name) == name]
                if found:
                    candidates = [(ep, 'alexa_legacy' if legacy else basis) for ep in found]
                    break
            if candidates:
                break
        choices[entity.registry_id] = candidates
    result = {}
    for rid, candidates in choices.items():
        if not candidates:
            result[rid] = {'status': 'no_match'}
            continue
        ep, basis = candidates[0]
        shared = sum(any(other.endpoint_id == ep.endpoint_id for other, _ in options)
                     for options in choices.values())
        valid_identity = (ep.endpoint_id.startswith('amzn1.alexa.endpoint') and bool(ep.appliance_id)
                          and sum(other.endpoint_id == ep.endpoint_id for other in endpoints) == 1
                          and sum(other.appliance_id == ep.appliance_id for other in endpoints) == 1)
        if len(candidates) != 1 or shared != 1 or not valid_identity:
            result[rid] = {'status': 'ambiguous'}
        else:
            result[rid] = {'status': 'unique', 'endpoint_id': ep.endpoint_id,
                           'name': ep.name, 'basis': basis}
    return result


def automatic_candidates(entities: list[Entity], endpoints: list[Endpoint],
                         bindings: list[Binding], exclusions=()) -> dict[str, dict]:
    """Strict opt-in enrollment: default HA name, union of current/legacy matches.

    Include already bound endpoints in ambiguity checks; removing one from the
    candidate pool must never make its duplicate look uniquely identifiable.
    Primary aliases are destinations, never evidence for automatic identity.
    """
    result = {}
    for entity in entities:
        rid = entity.registry_id
        if not entity.in_scope or not entity.enabled or not compatible_types(entity) or any(b.registry_id == rid for b in bindings):
            continue
        status = 'no_match'
        if rid in exclusions:
            result[rid] = {'status': 'manual_exclusion', 'reason': 'manual_exclusion'}
            continue
        try:
            alias = primary_alias(entity.aliases)
        except ValueError:
            result[rid] = {'status': 'no_alias', 'reason': 'invalid_primary_alias'}
            continue
        if not alias:
            result[rid] = {'status': 'no_alias', 'reason': 'no_primary_alias'}
            continue
        name = entity.default_name
        if not isinstance(name, str) or not name.strip():
            result[rid] = {'status': status, 'reason': 'missing_ha_name'}
            continue
        matches = [ep for ep in endpoints if compatible(entity, ep) and any(
            isinstance(value, str) and normalized(value) == normalized(name)
            for value in (ep.name, ep.legacy_name))]
        if matches:
            ep = matches[0]
            shared = any(other.registry_id != rid and other.in_scope
                         and compatible(other, ep) and isinstance(other.default_name, str)
                         and normalized(other.default_name) == normalized(name)
                         for other in entities)
            valid = (len(matches) == 1 and not shared and bool(rid)
                     and sum(other.registry_id == rid for other in entities) == 1
                     and ep.endpoint_id.startswith('amzn1.alexa.endpoint') and bool(ep.appliance_id)
                     and sum(other.endpoint_id == ep.endpoint_id for other in endpoints) == 1
                     and sum(other.appliance_id == ep.appliance_id for other in endpoints) == 1
                     and not any(b.endpoint_id == ep.endpoint_id or b.appliance_id == ep.appliance_id for b in bindings))
            if valid:
                trial = next(p for p in plan_all(entities, endpoints, bindings + [Binding(rid, ep.endpoint_id, ep.appliance_id)]) if p.registry_id == rid)
                if trial.action == Action.BLOCKED:
                    result[rid] = {'status': 'blocked', 'reason': trial.reason}
                    continue
                result[rid] = {'status': 'unique', 'endpoint_id': ep.endpoint_id,
                               'appliance_id': ep.appliance_id, 'name': ep.name,
                               'ha_name': name, 'alias': alias, 'reason': 'unique_default_name'}
                continue
            status = 'ambiguous'
        if not matches:
            reason = 'no_matching_alexa'
        elif len(matches) != 1:
            reason = 'duplicate_alexa_names'
        elif shared:
            reason = 'shared_ha_name'
        elif any(b.endpoint_id == ep.endpoint_id or b.appliance_id == ep.appliance_id for b in bindings):
            reason = 'endpoint_already_bound'
        else:
            reason = 'ambiguous_identity'
        result[rid] = {'status': status, 'reason': reason}
    return result
