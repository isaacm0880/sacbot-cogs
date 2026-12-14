"""Red-Web-Dashboard integration for VoiceLog.

The decorator is deferred because Dashboard may load after this cog.
"""
import typing

import discord
from redbot.core import commands


def dashboard_page(*args, **kwargs):
    def decorate(func):
        func.__dashboard_decorator_params__ = (args, kwargs)
        return func
    return decorate


class DashboardIntegration:
    @commands.Cog.listener()
    async def on_dashboard_cog_add(self, dashboard_cog: commands.Cog) -> None:
        """Register pages when Dashboard loads (or this cog loads after it)."""
        dashboard_cog.rpc.third_parties_handler.add_third_party(self)

    @dashboard_page(
        name="settings",
        description="Configure voice logs for a server.",
        methods=("GET", "POST"),
    )
    async def dashboard_settings(
        self,
        user_id: int,
        guild_id: int,
        **kwargs,
    ) -> typing.Dict[str, typing.Any]:
        """Edit VoiceLog configuration in the selected guild."""
        user = kwargs['user']
        guild = kwargs['guild']
        # OAuth login alone is not authorization to edit a guild's settings.
        if not (
            await self.bot.is_owner(user)
            or (
                isinstance(user, discord.Member)
                and (
                    user.guild_permissions.administrator
                    or user.guild_permissions.manage_guild
                )
            )
        ):
            return {"status": 1, "error_code": 403, "message": "Manage Server permission is required."}

        import wtforms

        config = self.config.guild(guild)
        current = await config.all()

        class SettingsForm(kwargs["Form"]):
            def __init__(self):
                super().__init__(prefix="voicelog_settings_")

            enabled = wtforms.SelectField("Enable voice logs", choices=[("yes", "Enabled"), ("no", "Disabled")], default="yes" if current["enabled"] else "no")
            include_bots = wtforms.BooleanField(
                "Include bots", default=current["include_bots"]
            )
            joins = wtforms.BooleanField("Log joins", default=current["joins"])
            leaves = wtforms.BooleanField("Log leaves", default=current["leaves"])
            submit = wtforms.SubmitField("Save settings")

        form = SettingsForm()
        if form.validate_on_submit():
            # Update only explicit, validated fields; settings are guild scoped.
            await config.enabled.set(form.enabled.data == "yes")
            await config.include_bots.set(bool(form.include_bots.data))
            await config.joins.set(bool(form.joins.data))
            await config.leaves.set(bool(form.leaves.data))
            return {
                "status": 0,
                "notifications": [
                    {"message": "sb-voicelog settings saved.", "category": "success"}
                ],
                "redirect_url": kwargs["request_url"],
            }

        return {
            "status": 0,
            "web_content": {
                "source": (
                    "<h3>VoiceLog settings</h3>"
                    "<p>Voice activity is logged in each voice channel's text chat.</p>"
                    "{{ form|safe }}"
                    "<p>Use the <code>sb!sb-voicelog exclude</code> command to set "
                    "channel exclusions.</p>"
                ),
                "form": form,
            },
        }
