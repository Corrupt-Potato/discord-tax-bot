import discord
from discord import app_commands
import os
from flask import Flask
from threading import Thread

TOKEN = os.getenv("DISCORD_TOKEN")
ALLOWED_CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

app = Flask('')

@app.route('/')
def home():
    return "Bot is alive."

def run():
    app.run(host='0.0.0.0', port=10000)

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()

# ---------------------------
# Federal Tax Brackets
# ---------------------------
def federal_tax_single(income):
    brackets = [
        (11925, 0.10),
        (48475, 0.12),
        (103350, 0.22),
        (197300, 0.24),
        (250525, 0.32),
        (626350, 0.35),
        (float("inf"), 0.37)
    ]
    tax = 0
    prev = 0
    for limit, rate in brackets:
        if income > limit:
            tax += (limit - prev) * rate
            prev = limit
        else:
            tax += (income - prev) * rate
            break
    return tax

def federal_tax_married(income):
    brackets = [
        (23850, 0.10),
        (96950, 0.12),
        (206700, 0.22),
        (394600, 0.24),
        (501050, 0.32),
        (751600, 0.35),
        (float("inf"), 0.37)
    ]
    tax = 0
    prev = 0
    for limit, rate in brackets:
        if income > limit:
            tax += (limit - prev) * rate
            prev = limit
        else:
            tax += (income - prev) * rate
            break
    return tax

# ---------------------------
# Virginia State Tax
# ---------------------------
def virginia_tax(income):
    brackets = [
        (3000, 0.02),
        (5000, 0.03),
        (17000, 0.05),
        (float("inf"), 0.0575)
    ]
    tax = 0
    prev = 0
    for limit, rate in brackets:
        if income > limit:
            tax += (limit - prev) * rate
            prev = limit
        else:
            tax += (income - prev) * rate
            break
    return tax

# ---------------------------
# Slash Command
# ---------------------------
@tree.command(name="prop_tax", description="Calculate your prop trader tax (VA)")
@app_commands.describe(
    gross_profit="Total profit from prop trading",
    fees="Evaluation or platform fees",
    filing_status="Single or Married"
)
async def prop_tax(
    interaction: discord.Interaction,
    gross_profit: float,
    fees: float,
    filing_status: str
):
    
    if interaction.channel_id != ALLOWED_CHANNEL_ID:
        await interaction.response.send_message(
            "❌ This command can only be used in #tax-calculator.",
            ephemeral=True
        )
        return

    federal_deduction = 0
    state_deduction = 0
    state_threshold = 0
    net_income = gross_profit - fees
    se_tax = net_income * 0.9235 * 0.153
    taxable_income = net_income - (se_tax / 2)
    no_tax = True if (net_income * 0.9235) < 400 else False

    if filing_status.lower() == "single":
        federal_deduction = 15750
        state_deduction = 8750 
        state_threshold = 11950
        federal = 0 if (taxable_income - federal_deduction) < 0 else federal_tax_single(taxable_income - federal_deduction)
    else:
        federal_deduction = 31500
        state_deduction = 17500
        state_threshold = 23900
        federal = 0 if (taxable_income - federal_deduction) < 0 else federal_tax_married(taxable_income - federal_deduction)

    state = 0 if (taxable_income - state_threshold) < 0 else virginia_tax(taxable_income - state_deduction)
    total_tax = se_tax + federal + state
    after_tax = net_income - total_tax

    if no_tax:
        message = f"""
    You do not pay any tax.
    
**Important Note: This is not financial/tax advice. 
It is just meant to serve as an estimate for the tax 
you would pay. Please speak to a tax professional for 
more accurate numbers.**
        """
    else:
        message = f"""
**Prop Trader Tax Estimate (Virginia)**
-----------------------------------------
Your filing status: **{filing_status.capitalize()}**

**NON-TAX INFO:**
-----------------------------------------
Gross Profit: **${gross_profit:,.2f}**
Fees: **${fees:,.2f}**
Net Income: **${net_income:,.2f}**

**DEDUCTIONS:**
-----------------------------------------
State Standard Deduction: **${state_deduction:,.2f}**
Federal Standard Deduction: **${federal_deduction:,.2f}**
Self-Employment Deduction: **${se_tax/2:,.2f}**

**TAX:**
-----------------------------------------
Self Employment Tax: **${se_tax:,.2f}**
Federal Tax: **${federal:,.2f}**
Virginia Tax: **${state:,.2f}**

**TOTALS:**
-----------------------------
Total Estimated Tax: **${total_tax:,.2f}**
After Tax Income: **${after_tax:,.2f}**

**Important Note: This is not financial/tax advice. 
It is just meant to serve as an estimate for the tax 
you would pay. Please speak to a tax professional for 
more accurate numbers.**
    """

    # Ephemeral response: only the user can see it
    await interaction.response.send_message(message, ephemeral=True)

# ---------------------------
# Ready Event
# ---------------------------
@client.event
async def on_ready():
    await tree.sync()
    print(f"Bot ready: {client.user}")
    
client.run(TOKEN)