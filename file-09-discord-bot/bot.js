// Connects to Discord and answers /ask and /reset.
import { Client, Events, GatewayIntentBits, MessageFlags, REST, Routes, SlashCommandBuilder } from 'discord.js';
import { askAI } from './ai.js';
import { createCooldown, createMemory, splitMessage } from './helpers.js';

for (const name of ['DISCORD_TOKEN', 'DISCORD_CLIENT_ID', 'GEMINI_API_KEY']) {
  if (!process.env[name]) { console.error(`${name} is missing. Add it to your .env file.`); process.exit(1); }
}

const cooldown = createCooldown(10);
const memory = createMemory();

const commands = [
  new SlashCommandBuilder().setName('ask').setDescription('Ask the AI helper a question')
    .addStringOption((option) => option.setName('question').setDescription('What do you want to know?').setRequired(true).setMaxLength(1500)),
  new SlashCommandBuilder().setName('reset').setDescription('Clear what the bot remembers in this channel'),
].map((command) => command.toJSON());

async function handleAsk(interaction) {
  const wait = cooldown(interaction.user.id);
  if (wait) {
    return interaction.reply({ content: `Please wait ${wait} seconds before you ask again.`, flags: MessageFlags.Ephemeral });
  }

  await interaction.deferReply(); // Discord needs a response within 3 seconds
  try {
    const question = interaction.options.getString('question', true);
    const answer = await askAI(memory.get(interaction.channelId), question);
    memory.add(interaction.channelId, question, answer);

    const [first, ...others] = splitMessage(answer);
    await interaction.editReply(first);
    for (const part of others) await interaction.followUp(part);
  } catch (err) {
    console.error(err.message);
    await interaction.editReply('Sorry, I could not get an answer. Please try again in a minute.');
  }
}

const client = new Client({
  intents: [GatewayIntentBits.Guilds],
  allowedMentions: { parse: [] }, // the bot can never ping @everyone
});

client.once(Events.ClientReady, () => console.log(`${client.user.tag} is online`));
client.on(Events.Error, (err) => console.error(err.message));
client.on(Events.InteractionCreate, async (interaction) => {
  if (!interaction.isChatInputCommand()) return;
  try {
    if (interaction.commandName === 'ask') await handleAsk(interaction);
    if (interaction.commandName === 'reset') {
      memory.clear(interaction.channelId);
      await interaction.reply({ content: 'Done. I have forgotten this chat.', flags: MessageFlags.Ephemeral });
    }
  } catch (err) {
    console.error(err.message); // one failed request must not stop the bot
  }
});

await new REST().setToken(process.env.DISCORD_TOKEN)
  .put(Routes.applicationCommands(process.env.DISCORD_CLIENT_ID), { body: commands });
await client.login(process.env.DISCORD_TOKEN);
