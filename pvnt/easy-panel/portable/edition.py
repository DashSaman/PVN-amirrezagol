"""PV Network Community policy. Local build policy, never a request parameter."""
from dataclasses import dataclass

FEATURES = frozenset({'tunnel','cluster','ingress','backup','diagnostics'})
REQUIRES = {'checkpoint':'backup','ha-unbind':'ingress','apply':'tunnel','ha-add':'cluster','ha-start':'cluster','ha-bind':'ingress',
            'ha-intake':'ingress','ha-renew':'ingress','ha-attach':'ingress','ha-reorder':'ingress','ha-trial':'diagnostics','continuity':'diagnostics','test':'diagnostics'}

@dataclass(frozen=True)
class Plan:
    name: str
    features: frozenset
    def allowed(self,feature):
        return feature in FEATURES and feature in self.features
    def deployment(self):
        return dict(state=self.name,management_allowed=self.allowed('tunnel'),service_action='none')

# Future commercial builds can resolve verified server-side entitlements here.
# A plan controls new operations only. Never terminate existing data-plane sessions.
def current():
    return Plan('community',FEATURES)

def permit(op):
    return op not in REQUIRES or current().allowed(REQUIRES[op])
