from __future__ import annotations
from typing import List

class Type:
    def join(self, other: "Type") -> "Type":
        raise NotImplementedError #makes the Type classes to do the join to avoid unsoundness
    def widen(self, other: "Type") -> "Type":
        return self.join(other)
    def narrow_with_isinstance(self, cls_name: str) -> "Type":
        return self
    def __repr__(self):
        return self.__class__.__name__

class Unknown(Type):
    def join(self, other: "Type") -> "Type":
        return other

class NoneType(Type):
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, NoneType):
            return self
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])

class BoolType(Type):
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, BoolType):
            return self
        if isinstance(other, IntType):
            return other
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])

class IntType(Type):
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, IntType) or isinstance(other, BoolType):
            return self
        if isinstance(other, FloatType):
            return other
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])

class FloatType(Type):
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, FloatType):
            return self
        if isinstance(other, IntType) or isinstance(other, BoolType):
            return self
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])

class StrType(Type):
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, StrType):
            return self
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])

class ListType(Type):
    def __init__(self, elem: Type):
        self.elem = elem
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, ListType):
            return ListType(self.elem.join(other.elem))
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])
    def __repr__(self):
        return f"List[{self.elem!r}]"

class DictType(Type):
    def __init__(self, key_t: Type, val_t: Type):
        self.key_t = key_t
        self.val_t = val_t
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, DictType):
            return DictType(self.key_t.join(other.key_t), self.val_t.join(other.val_t))
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])
    def __repr__(self):
        return f"Dict[{self.key_t!r}, {self.val_t!r}]"

class TupleType(Type):
    def __init__(self, elems: List[Type]):
        self.elems = elems
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, TupleType) and len(other.elems) == len(self.elems):
            return TupleType([a.join(b) for a,b in zip(self.elems, other.elems)])
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])
    def __repr__(self):
        return "Tuple[" + ", ".join(repr(e) for e in self.elems) + "]"

class CallableType(Type):
    def __init__(self, param_types: List[Type], ret: Type):
        self.param_types = param_types
        self.ret = ret
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, CallableType):
            pt = [a.join(b) for a,b in zip(self.param_types, other.param_types)]
            return CallableType(pt, self.ret.join(other.ret))
        if isinstance(other, UnionType):
            return other.join(self)
        return UnionType([self, other])
    def __repr__(self):
        return f"Callable[{self.param_types!r} -> {self.ret!r}]"

class UnionType(Type):
    def __init__(self, members: List[Type]):
        flat = []
        for m in members:
            if isinstance(m, UnionType):
                flat.extend(m.members)
            else:
                flat.append(m)
        seen = set()
        out = []
        for m in flat:
            k = repr(m)
            if k not in seen:
                seen.add(k)
                out.append(m)
        self.members = out
    def join(self, other: "Type") -> "Type":
        if isinstance(other, Unknown):
            return self
        if isinstance(other, UnionType):
            return UnionType(self.members + other.members)
        if any(isinstance(m, FloatType) for m in self.members) and isinstance(other, IntType):
            new_members = [FloatType() if isinstance(x, IntType) else x for x in self.members]
            return UnionType(new_members)
        if narrow_with_isinstance(UnionType):
            return self    
        return UnionType(self.members + [other])
    def __repr__(self):
        return "Union[" + ", ".join(repr(m) for m in self.members) + "]"

def mk_type_from_name(name: str) -> Type:
    n = name.lower()
    if n == 'int':
        return IntType()
    if n == 'float':
        return FloatType()
    if n == 'bool':
        return BoolType()
    if n == 'none':
        return NoneType()
    if n == 'str':
        return StrType()
    if n == 'unknown':
        return Unknown()
    return Unknown()
