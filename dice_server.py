#!/usr/bin/env python3
"""
Simple Dice Roller MCP Server - Roll dice, flip coins, and handle D&D mechanics
"""
import os
import sys
import logging
import random
import re
from datetime import datetime, timezone
from mcp.server.fastmcp import FastMCP

# Configure logging to stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("dice-server")

# Initialize MCP server - NO PROMPT PARAMETER!
mcp = FastMCP("dice")

# === UTILITY FUNCTIONS ===

def parse_dice_notation(notation):
    """Parse dice notation like '2d6', '1d20+5', '3d8-2'"""
    # Clean the input
    notation = notation.replace(" ", "").lower()
    
    # Match patterns like 2d6, 1d20+5, 3d8-2
    pattern = r'^(\d*)d(\d+)([+-]\d+)?$'
    match = re.match(pattern, notation)
    
    if not match:
        return None
    
    num_dice = int(match.group(1)) if match.group(1) else 1
    die_size = int(match.group(2))
    modifier = int(match.group(3)) if match.group(3) else 0
    
    # Validate reasonable limits
    if num_dice > 100 or die_size > 1000 or num_dice < 1 or die_size < 2:
        return None
    
    return num_dice, die_size, modifier

def roll_dice(num_dice, die_size):
    """Roll dice and return individual results"""
    return [random.randint(1, die_size) for _ in range(num_dice)]

def format_dice_result(rolls, modifier, notation):
    """Format dice roll results nicely"""
    total = sum(rolls) + modifier
    
    if len(rolls) == 1 and modifier == 0:
        return f"🎲 {notation}: **{total}**"
    
    rolls_str = " + ".join(map(str, rolls))
    
    if modifier > 0:
        return f"🎲 {notation}: [{rolls_str}] + {modifier} = **{total}**"
    elif modifier < 0:
        return f"🎲 {notation}: [{rolls_str}] - {abs(modifier)} = **{total}**"
    else:
        return f"🎲 {notation}: [{rolls_str}] = **{total}**"

# === MCP TOOLS ===

@mcp.tool()
async def roll(dice_notation: str = "1d6") -> str:
    """Roll dice using standard notation like 1d6, 2d10+3, 1d20-1"""
    logger.info(f"Rolling dice: {dice_notation}")
    
    try:
        if not dice_notation.strip():
            dice_notation = "1d6"
        
        parsed = parse_dice_notation(dice_notation.strip())
        if not parsed:
            return "❌ Invalid dice notation. Use formats like: 1d6, 2d10+3, 3d8-2"
        
        num_dice, die_size, modifier = parsed
        rolls = roll_dice(num_dice, die_size)
        
        return format_dice_result(rolls, modifier, dice_notation)
        
    except Exception as e:
        logger.error(f"Error rolling dice: {e}")
        return f"❌ Error rolling dice: {str(e)}"

@mcp.tool()
async def coin_flip(count: str = "1") -> str:
    """Flip one or more coins"""
    logger.info(f"Flipping {count} coin(s)")
    
    try:
        count_int = int(count.strip()) if count.strip() else 1
        
        if count_int < 1 or count_int > 100:
            return "❌ Please flip between 1 and 100 coins"
        
        flips = ["Heads" if random.choice([True, False]) else "Tails" for _ in range(count_int)]
        
        if count_int == 1:
            return f"🪙 **{flips[0]}**"
        else:
            heads = flips.count("Heads")
            tails = flips.count("Tails")
            flips_str = ", ".join(flips)
            return f"🪙 {count_int} coins: {flips_str}\n\n📊 Summary: {heads} Heads, {tails} Tails"
            
    except ValueError:
        return f"❌ Invalid count: {count}. Please use a number."
    except Exception as e:
        logger.error(f"Error flipping coins: {e}")
        return f"❌ Error flipping coins: {str(e)}"

@mcp.tool()
async def dnd_ability_scores(method: str = "4d6_drop_lowest") -> str:
    """Generate D&D ability scores using different methods"""
    logger.info(f"Generating ability scores with method: {method}")
    
    try:
        method = method.strip().lower()
        abilities = ["Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"]
        
        if method == "4d6_drop_lowest" or method == "":
            # Roll 4d6, drop lowest for each ability
            scores = []
            details = []
            for ability in abilities:
                rolls = roll_dice(4, 6)
                rolls.sort(reverse=True)
                score = sum(rolls[:3])  # Take top 3
                scores.append(score)
                details.append(f"{ability}: {score} (rolled {rolls}, dropped {rolls[3]})")
            
            total = sum(scores)
            modifier_total = sum((score - 10) // 2 for score in scores)
            
            return f"""⚔️ D&D Ability Scores (4d6 drop lowest):

{chr(10).join(details)}

📊 Total: {total} (Average: {total/6:.1f})
🎯 Total Modifiers: {modifier_total:+d}"""
            
        elif method == "3d6":
            # Straight 3d6 for each ability
            scores = []
            details = []
            for ability in abilities:
                rolls = roll_dice(3, 6)
                score = sum(rolls)
                scores.append(score)
                details.append(f"{ability}: {score}")
            
            total = sum(scores)
            modifier_total = sum((score - 10) // 2 for score in scores)
            
            return f"""⚔️ D&D Ability Scores (3d6):

{chr(10).join(details)}

📊 Total: {total} (Average: {total/6:.1f})
🎯 Total Modifiers: {modifier_total:+d}"""
            
        elif method == "point_buy":
            return """📖 Point Buy System:
Start with all abilities at 8
You have 27 points to spend
Cost per point: 8→9 (1pt), 9→10 (1pt), 10→11 (1pt), 11→12 (1pt), 12→13 (1pt), 13→14 (1pt), 14→15 (2pts), 15→16 (2pts)
Maximum ability score: 15 before racial bonuses"""
            
        else:
            return "❌ Unknown method. Use: 4d6_drop_lowest, 3d6, or point_buy"
            
    except Exception as e:
        logger.error(f"Error generating ability scores: {e}")
        return f"❌ Error generating ability scores: {str(e)}"

@mcp.tool()
async def dnd_spell_damage(spell_level: str = "1", damage_die: str = "1d4") -> str:
    """Calculate D&D spell damage with scaling"""
    logger.info(f"Calculating spell damage: level {spell_level}, die {damage_die}")
    
    try:
        level = int(spell_level.strip()) if spell_level.strip() else 1
        
        if level < 1 or level > 9:
            return "❌ Spell level must be between 1 and 9"
        
        # Parse base damage
        parsed = parse_dice_notation(damage_die.strip())
        if not parsed:
            return "❌ Invalid damage die notation. Use formats like: 1d4, 2d6, 3d8"
        
        num_dice, die_size, modifier = parsed
        
        # Common spell scaling patterns
        if "fire" in damage_die.lower() or "fireball" in damage_die.lower():
            # Fireball: 8d6 at 3rd level, +1d6 per level above
            if level < 3:
                return "❌ Fireball is a 3rd level spell minimum"
            total_dice = 8 + (level - 3)
            rolls = roll_dice(total_dice, 6)
        else:
            # Most spells: add dice for higher levels
            additional_dice = level - 1
            total_dice = num_dice + additional_dice
            rolls = roll_dice(total_dice, die_size)
        
        total = sum(rolls) + modifier
        rolls_str = " + ".join(map(str, rolls))
        
        result = f"⚡ Spell Damage (Level {level}):\n"
        result += f"🎲 {total_dice}d{die_size}"
        if modifier != 0:
            result += f"{modifier:+d}"
        result += f": [{rolls_str}]"
        if modifier != 0:
            if modifier > 0:
                result += f" + {modifier}"
            else:
                result += f" - {abs(modifier)}"
        result += f" = **{total} damage**"
        
        return result
        
    except ValueError:
        return f"❌ Invalid spell level: {spell_level}. Please use a number 1-9."
    except Exception as e:
        logger.error(f"Error calculating spell damage: {e}")
        return f"❌ Error calculating spell damage: {str(e)}"

@mcp.tool()
async def advantage_roll(dice_notation: str = "1d20") -> str:
    """Roll with advantage (roll twice, take higher)"""
    logger.info(f"Rolling with advantage: {dice_notation}")
    
    try:
        if not dice_notation.strip():
            dice_notation = "1d20"
        
        parsed = parse_dice_notation(dice_notation.strip())
        if not parsed:
            return "❌ Invalid dice notation. Use formats like: 1d20, 1d20+5"
        
        num_dice, die_size, modifier = parsed
        
        # For advantage, we only support single die rolls
        if num_dice != 1:
            return "❌ Advantage rolls only work with single dice (like 1d20+3)"
        
        roll1 = random.randint(1, die_size)
        roll2 = random.randint(1, die_size)
        higher = max(roll1, roll2)
        total = higher + modifier
        
        result = f"🎲 Advantage {dice_notation}: "
        result += f"[{roll1}, {roll2}] → **{higher}**"
        if modifier != 0:
            result += f" {modifier:+d} = **{total}**"
        
        return result
        
    except Exception as e:
        logger.error(f"Error rolling with advantage: {e}")
        return f"❌ Error rolling with advantage: {str(e)}"

@mcp.tool()
async def disadvantage_roll(dice_notation: str = "1d20") -> str:
    """Roll with disadvantage (roll twice, take lower)"""
    logger.info(f"Rolling with disadvantage: {dice_notation}")
    
    try:
        if not dice_notation.strip():
            dice_notation = "1d20"
        
        parsed = parse_dice_notation(dice_notation.strip())
        if not parsed:
            return "❌ Invalid dice notation. Use formats like: 1d20, 1d20+5"
        
        num_dice, die_size, modifier = parsed
        
        # For disadvantage, we only support single die rolls
        if num_dice != 1:
            return "❌ Disadvantage rolls only work with single dice (like 1d20+3)"
        
        roll1 = random.randint(1, die_size)
        roll2 = random.randint(1, die_size)
        lower = min(roll1, roll2)
        total = lower + modifier
        
        result = f"🎲 Disadvantage {dice_notation}: "
        result += f"[{roll1}, {roll2}] → **{lower}**"
        if modifier != 0:
            result += f" {modifier:+d} = **{total}**"
        
        return result
        
    except Exception as e:
        logger.error(f"Error rolling with disadvantage: {e}")
        return f"❌ Error rolling with disadvantage: {str(e)}"

@mcp.tool()
async def random_number(min_val: str = "1", max_val: str = "100") -> str:
    """Generate a random number between min and max values"""
    logger.info(f"Generating random number between {min_val} and {max_val}")
    
    try:
        min_int = int(min_val.strip()) if min_val.strip() else 1
        max_int = int(max_val.strip()) if max_val.strip() else 100
        
        if min_int > max_int:
            return "❌ Minimum value cannot be greater than maximum value"
        
        if max_int - min_int > 1000000:
            return "❌ Range too large. Please use a smaller range."
        
        result = random.randint(min_int, max_int)
        
        return f"🔢 Random number ({min_int} to {max_int}): **{result}**"
        
    except ValueError:
        return f"❌ Invalid number format. Please use integers."
    except Exception as e:
        logger.error(f"Error generating random number: {e}")
        return f"❌ Error generating random number: {str(e)}"

# === SERVER STARTUP ===
if __name__ == "__main__":
    logger.info("Starting Dice Roller MCP server...")
    
    try:
        mcp.run(transport='stdio')
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)