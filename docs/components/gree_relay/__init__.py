import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.types import ConfigType

CONF_ALLOWED_CLIENT = "allowed_client"

DEPENDENCIES = ["wifi", "network", "socket"]
AUTO_LOAD = ["socket"]

gree_relay_ns = cg.esphome_ns.namespace("gree_relay")
GreeRelay = gree_relay_ns.class_("GreeRelay", cg.Component)


def _consume_sockets(config: ConfigType) -> ConfigType:
    from esphome.components import socket

    socket.consume_sockets(2, "gree_relay", socket.SocketType.UDP)(config)
    return config


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(GreeRelay),
            cv.Required(CONF_ALLOWED_CLIENT): cv.ipv4address,
        }
    ).extend(cv.COMPONENT_SCHEMA),
    _consume_sockets,
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_allowed_client(str(config[CONF_ALLOWED_CLIENT])))
